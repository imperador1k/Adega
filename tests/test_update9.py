from pathlib import Path
import tempfile,unittest,os,json,time,subprocess,sqlite3,socket,ssl,threading,functools,http.server,resource
from unittest.mock import patch
from update import bundle as b,client,transaction as t,sign,boot,setup

class Hooks:
    def in_use(self):return set()
    def safe(self):pass
    def validate(self,path):pass
    def activate(self,parts):pass

class Lab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.key=self.root/'test-only'
        self.pub=self.root/'test.pub'
        self.server=self.root/'https'
        self.server.mkdir()
        self.cache=self.root/'runtime'
        self.cache.mkdir()
        self.store=t.Store(self.cache)
        self.items={'tv/launcher.py':b'pass','core/backend/core_v2/test.py':b'pass','server/afterhours/api.py':b'pass',
                    'server/afterhours/static/play.js':b'old','server/afterhours/packs/cards.json':b'{}'}
        self.store.seed(self.items.items(),'1.0-rc8')
        self.openssl('genpkey','-algorithm','ED25519','-out',self.key)
        self.openssl('pkey','-in',self.key,'-pubout','-out',self.pub)
        self.h=Hooks()
        self.release(9)

    def openssl(self,*args):subprocess.run(['openssl',*args],capture_output=True,check=True)
    def release(self,seq,parts=b.PARTS):
        tmp=self.root/str(seq)
        now=int(time.time())
        items={k:v if k.endswith('.sql') else v+b' ' for k,v in self.items.items()}
        m=b.package(items.items(),tmp,parts,version='1.0-rc'+str(seq),sequence=seq,notes='Ensaio',
                    created=now,expires=now+300,channel='stable',commits=dict.fromkeys(('Adega','ADEGA-OS','Adega-Website'),'a'*40))
        self.env=sign.sign(tmp,self.key,self.pub,b.sha(b.encode(m)),self.server,'stable')
        self.file=self.server/'stable'/(m['sha256']+'.zip')
    def apply(self):self.store.apply(self.env,self.pub,self.file,self.h)

    def test_https_restart_and_replay(self):
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*a):pass
        self.openssl('req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost','-keyout',self.root/'tls.key','-out',self.root/'ca')
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.root/'ca',self.root/'tls.key')
        with http.server.HTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=self.server)) as srv:
            srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            config={'origin':'https://localhost:'+str(srv.server_port)}
            with self.assertRaises(ssl.SSLError):client.check(self.store,config,self.pub)
            with patch.dict(os.environ,SSL_CERT_FILE=str(self.root/'ca')):
                client.check(self.store,config,self.pub)
            srv.shutdown()
        client.install(self.store,self.pub,self.store.read()['candidate'],self.h)
        with self.assertRaisesRegex(ValueError,'REPLAY'):self.apply()
        self.release(91,['content'])
        self.h.activate=lambda parts:(_ for _ in ()).throw(KeyboardInterrupt())
        with self.assertRaises(KeyboardInterrupt):self.apply()
        boot.recover(self.store)
        self.assertEqual(self.store.read()['status'],'RECOVERED')
        self.assertTrue(os.readlink(self.cache/'current').startswith('release-9-'))
        with self.assertRaisesRegex(ValueError,'REPLAY'):self.apply()

    def test_failure_after_switch(self):
        with patch.object(self.h,'activate',side_effect=[RuntimeError(),None]):
            with self.assertRaises(RuntimeError):self.apply()
        self.assertEqual(os.readlink(self.cache/'current'),'release-initial')
        self.assertEqual(self.store.read()['status'],'RECOVERED')

    def test_gates(self):
        with self.store.lock(),self.assertRaises(BlockingIOError),self.store.lock():pass
        with patch('shutil.disk_usage',return_value=type('Disk',(),{'free':1})),self.assertRaisesRegex(ValueError,'SPACE'):self.apply()
        with patch.object(self.h,'safe',side_effect=ValueError('BUSY')),self.assertRaisesRegex(ValueError,'BUSY'):self.apply()
        with patch.object(self.h,'validate',side_effect=ValueError('invalid')),self.assertRaises(ValueError):self.apply()
        self.assertEqual(os.readlink(self.cache/'current'),'release-initial')

    def test_integrity(self):
        env=json.loads(self.env)
        env['signature']='A'*88
        with self.assertRaises(ValueError):b.authenticate(b.encode(env),self.pub,'stable')
        with self.assertRaises(ValueError):b.authenticate(self.env,self.pub,'beta')
        with patch('time.time',return_value=time.time()+301),self.assertRaisesRegex(ValueError,'EXPIRED'):self.apply()
        self.file.write_bytes(b'broken')
        with self.assertRaisesRegex(ValueError,'HASH'):self.apply()
        for path in ('../escape','/tv/a.py','tv/adega_ui/../../a.py','tv/adega_ui/secret.key'):
            with self.assertRaises(ValueError):b.name(path)
        with self.assertRaises(ValueError):b.authenticate(b'{}x',self.pub,'stable')

    def test_drift_and_symlink(self):
        path=self.cache/'current/tv/launcher.py'
        path.write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'DRIFT'):self.apply()
        path.unlink()
        path.symlink_to(self.pub)
        with self.assertRaisesRegex(ValueError,'PERMISSIONS'):self.apply()

    def test_preserve_unknown_and_schema(self):
        unknown=self.cache/'release-owner'
        unknown.mkdir()
        (unknown/'keep').write_bytes(b'owner')
        self.apply()
        self.assertEqual((unknown/'keep').read_bytes(),b'owner')
        self.items['core/backend/migrations/001_initial.sql']=b'-- unexpected'
        self.release(10)
        with self.assertRaisesRegex(ValueError,'SCHEMA'):self.apply()

    def test_loaded_tree(self):
        self.h.in_use=lambda:{'release-initial'}
        for i in range(10,13):
            self.release(i,['content'])
            self.apply()
        self.assertTrue((self.cache/'release-initial/tv/launcher.py').is_file())

    def test_partial(self):
        self.release(10,['web'])
        self.apply()
        active=self.cache/'current'
        self.assertEqual((active/'server/afterhours/static/play.js').read_bytes(),b'old ')
        self.assertEqual((active/'server/afterhours/packs/cards.json').read_bytes(),b'{}')
        self.release(11,['content'])
        self.apply()
        self.assertEqual((active/'server/afterhours/packs/cards.json').read_bytes(),b'{} ')
        self.store.rollback(self.h)
        self.assertEqual((active/'server/afterhours/packs/cards.json').read_bytes(),b'{}')
        self.assertEqual((active/'server/afterhours/static/play.js').read_bytes(),b'old ')

    def test_no_network(self):
        for error in (socket.gaierror,TimeoutError,ConnectionResetError):
            with patch('update.client.fetch',side_effect=error),self.assertRaises(error):
                client.check(self.store,{'origin':'https://localhost'},self.pub)
        self.assertEqual(self.store.read()['active'],'release-initial')

    def test_wal(self):
        db=self.root/'party.sqlite3'
        c=sqlite3.connect(db)
        self.addCleanup(c.close)
        c.executescript('PRAGMA journal_mode=WAL;CREATE TABLE checkpoint(x);CREATE TABLE keep(x);INSERT INTO keep VALUES(42);')
        t.backup(db,self.root/'dest')
        out=sqlite3.connect(self.root/'dest')
        self.assertEqual(out.execute('SELECT x FROM keep').fetchone()[0],42)
        out.close()
        c.execute('INSERT INTO checkpoint VALUES(1)')
        c.commit()
        with self.assertRaisesRegex(ValueError,'BUSY'):t.backup(db,self.root/'second')

    def test_real_tree(self):
        osroot=Path(os.environ.get('ADEGA_OS_REPO','../os'))
        if not (osroot/'scripts/release.json').exists():self.skipTest('requer clone de ADEGA-OS')
        items=list(b.sources(Path.cwd(),osroot))
        self.items=dict(items)
        self.release(10)
        store=t.Store(self.root)
        store.seed(items)
        clock=time.perf_counter
        start=clock()
        b.authenticate(self.env,self.pub,'stable')
        verify=clock()
        store.apply(self.env,self.pub,self.file,self.h)
        end=clock()
        store.rollback(self.h)
        print('LAB',len(items),self.file.stat().st_size,len(self.env),verify-start,end-verify,clock()-end,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        clean=self.root/'fresh'
        clean.mkdir()
        with patch.object(setup,'CODE',self.root/'code'),patch.object(setup,'UNITS',self.root/'units'),patch('update.agent.VENV',__import__('sys').executable):
            for i in range(2):setup.install(clean,osroot,self.pub,b.sha(self.pub.read_bytes()),'https://localhost')

class Control(unittest.TestCase):
    def test_owner_only_and_asset_contract(self):
        from deployment.web_remote import create_app
        with tempfile.TemporaryDirectory() as td:
            client=create_app('localhost',party=Path(td)/'db',address='127.0.0.1',
                forward=lambda *a:(200,b'{"role":"OWNER","account_id":1}')).test_client()
            base='https://localhost:9445'
            def call(data,auth=''):
                return client.post('/api/party/updates',base_url=base,json=data,headers={'Origin':base,'Authorization':auth})
            self.assertEqual(call({'action':'install'}).status_code,403)
            self.assertEqual(call({'action':'check'},'Party test').status_code,403)
            self.assertEqual(call({'action':'check','url':'external'},'Bearer test').status_code,400)
            self.assertEqual(call({'action':'shell'},'Bearer test').status_code,400)
            with patch('afterhours.api.socket.socket') as sock:
                sock.return_value.__enter__.return_value.makefile.return_value.readline.return_value=b'{"summary":"ok"}'
                self.assertEqual(call({'action':'status'},'Bearer test').json,{'summary':'ok'})
            page=client.get('/after/',base_url=base)
            self.assertIn(b'play.js?v=',page.data)
            self.assertEqual(page.headers['Cache-Control'],'no-store')
            asset=client.get('/after/play.js?v=0012',base_url=base)
            self.assertEqual(asset.status_code,200)
            asset.close()
            self.assertEqual(client.get('/api/party/catalog?v=1',base_url=base).status_code,400)
