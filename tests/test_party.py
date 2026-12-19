import concurrent.futures
import json
import tempfile
import unittest
from pathlib import Path
from afterhours.catalog import load,validate,TITLES
from afterhours.engine import Engine,FLOW
from deployment.web_remote import create_app


class Party(unittest.TestCase):
    def setUp(self):
        self.now=2000000000
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file=Path(self.tmp.name)/'data'
        self.e=Engine(self.file,lambda:self.now)
        self.addCleanup(self.e.db.close)

    def start(self,game='quiz',n=4,**config):
        self.e.create('owner',dict(game=game,rounds=1,**config))
        r=self.e.r
        self.keys=[self.e.join(dict(name='Pessoa '+str(i),pin=r['pin'])) for i in range(n)]
        self.e.advance()
        return r

    def send(self,i,v):
        self.e.submit(i,{'room':self.e.r['id'],'step':self.e.r['step'],'value':v})

    def test_presence_is_private_and_ephemeral(self):
        from afterhours.guide import guides
        self.assertEqual(set(guides(load())),set(TITLES))
        self.start()
        self.assertTrue(self.e.view(screen=True)['players'][0]['online'])
        self.send(0,self.e.r['card']['answer'])
        self.assertEqual(self.e.view(screen=True)['received'],1)
        self.assertNotIn('received',self.e.view(1))
        self.assertNotIn('online',self.e.view(1)['players'][0])
        self.now+=36
        self.assertFalse(self.e.view(screen=True)['players'][0]['online'])

    def test_quiz_groups(self):
        for size in (4,8,12,20):
            r=self.start(n=size)
            self.assertNotIn('answer',self.e.view(0).keys())
            def send(i):
                with self.e.lock:
                    try:
                        self.send(i,r['card']['answer'])
                        return 1
                    except ValueError:
                        return 0
            with concurrent.futures.ThreadPoolExecutor(12) as pool:
                self.assertEqual(sum(pool.map(send,list(range(size))*2)),size)
            self.e.advance()
            self.assertEqual([p['score'] for p in r['players']],[100]*size)
            self.e.advance()
            self.assertEqual(r['phase'],'podium')
            self.assertIsNone(self.e.history('Amigos')[0]['scores'][0]['name'])
            self.e.r=None

    def test_all_games(self):
        for g in TITLES:
            r=self.start(g)
            for phase,duration in FLOW[r['game']]:
                self.assertEqual(phase,self.e.view()['phase'])
                for i in range(4):
                    v=self.e.view(i)
                    if v['canAnswer']:
                        self.send(i,'Passo')
                self.now+=duration
                self.e.tick()
            self.assertEqual(self.e.view()['phase'],'result')
            self.e.advance()
            self.assertEqual(self.e.view()['phase'],'podium')
            self.e.r=None

    def test_privacy(self):
        r=self.start('spy')
        spy=r['spies'][0]
        self.assertNotIn('secret',self.e.view(screen=True))
        self.assertEqual(self.e.view(spy)['secret'],'És o impostor')
        self.assertEqual(self.e.view((spy+1)%4)['secret'],r['card']['word'])
        self.e.r=None
        r=self.start('forbidden')
        self.assertNotIn('secret',self.e.view((r['turn']+1)%4))
        self.assertNotIn(r['card']['word'],self.e.view()['prompt'])

    def test_anonymous(self):
        self.start('anonymous')
        self.send(0,'O bolo está de férias')
        self.assertNotIn('bolo',json.dumps(self.e.view(1)))
        self.e.advance()
        self.assertIn('bolo',self.e.view(1)['options'][0])
        with self.assertRaises(ValueError):
            self.send(0,0)
        self.assertEqual(self.e.view(1)['excluded'],[])

    def test_never(self):
        self.start('never')
        self.send(0,0)
        self.send(1,1)
        self.e.advance()
        self.assertNotIn('bars',self.e.view()['result'])
        self.assertNotIn('answers',self.e.db.execute('SELECT data FROM checkpoint').fetchone()[0])

    def test_recover(self):
        self.start()
        e=Engine(self.file,lambda:self.now)
        self.addCleanup(e.db.close)
        self.assertEqual(e.player(self.keys[1]),1)
        self.assertEqual(e.r['phase'],'lobby')
        self.now+=14500
        e.tick()
        with self.assertRaises(PermissionError):
            e.player(self.keys[1])

    def test_validation(self):
        cards=load()
        with self.assertRaises(ValueError):
            validate(cards+cards[:1])
        with self.assertRaises(ValueError):
            validate([{**cards[0],'answer':90}])

    def test_anti_repeat(self):
        seen=set()
        for _ in range(15):
            r=self.start()
            self.assertNotIn(r['card']['id'],seen)
            seen.add(r['card']['id'])
            self.e.r=None

    def test_api(self):
        def core(path,method,body,token):
            self.assertEqual(path,'auth/me')
            return 200,json.dumps(dict(account_id=7,role='OWNER' if token=='Bearer host' else 'GUEST')).encode()
        app=create_app('adega.home.arpa',forward=core,party=':memory:',address='10.1.1.2')
        cl=app.test_client()
        origin='https://adega.home.arpa:9445'
        page=cl.get('/after/',base_url=origin)
        self.assertIn("connect-src 'self' wss://adega.home.arpa:9445;",page.headers['Content-Security-Policy'])
        page.close()
        self.assertNotIn("wss:",cl.get('/api/party/catalog',base_url=origin).headers['Content-Security-Policy'])
        def post(op,token='',**data):
            return cl.post('/api/party/'+op,base_url=origin,json=data,headers={'Origin':origin,'Authorization':token})
        for token in ('','Party guest','Bearer guest'):
            self.assertEqual(post('host',token,command='create').status_code,403)
        room=post('host','Bearer host',command='create').json
        self.assertEqual(cl.get('/api/party/screen',base_url=origin).status_code,403)
        self.assertEqual(cl.post('/api/party/join',base_url=origin,json={}).status_code,403)
        self.assertEqual(post('join',pin='x',name='Ana').status_code,400)
        key=post('join',pin=room['pin'],name='Ana').json['token']
        self.assertEqual(post('state','Party '+key).json['me'],0)
        self.assertEqual(post('host','Party '+key,command='next').status_code,403)
        self.assertEqual(post('state','Party '+'x'*43).status_code,403)
        self.assertEqual(post('host','Bearer host',room=room['room'],step=0,command='next').json['phase'],'answer')
        self.assertEqual(post('host','Bearer host',room=room['room'],step=0,command='next').status_code,400)

class Groups(unittest.TestCase):
    def test_authored(self):
        e=Engine(':memory:')
        self.addCleanup(e.db.close)
        e.question(dict(prompt='Quantos sóis?',choices=['Um','Dois'],note='Um no nosso sistema.'))
        e.create('owner',dict(category='Da casa',group='A',rounds=1))
        e.join(dict(pin=e.r['pin'],profile=True,name='Joana'))
        e.advance()
        e.submit(0,dict(step=1,room=e.r['id'],value=e.r['card']['answer']))
        e.advance()
        e.advance()
        self.assertEqual(e.season('A')['hall'][0]['wins'],1)
        self.assertEqual(e.season('B')['hall'],[])

class Modes(unittest.TestCase):
    def setUp(self):
        self.e=Engine(':memory:')
        self.addCleanup(self.e.db.close)

    def test_scoring(self):
        for kind in ('choice','order','estimate','boolean'):
            e=self.e
            e.cards=[next(c for c in load() if c.get('kind')==kind)]
            e.create('owner',dict(rounds=1,teams=True))
            r=e.r
            for i in range(4):
                e.join(dict(name='A'+str(i),pin=r['pin']))
            e.advance()
            e.submit(0,dict(value=r['card']['answer'],room=r['id'],step=1))
            if kind=='estimate':
                e.submit(1,dict(value=r['card']['answer']+2,room=r['id'],step=1))
            e.advance()
            self.assertEqual(e.board()[0]['score'],100)
            self.assertEqual(e.board()[1]['score'],0)
            e.r=None

    def test_data_roundtrip(self):
        from afterhours.manage import backup,restore
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'copy.json'
            e=self.e
            e.question(dict(prompt='Quantas estrelas tem a bandeira da União Europeia?',choices=['12','27'],note='São doze.'))
            e.create('o',{})
            token=e.join(dict(name='Teste',pin=e.r['pin']))
            backup(e,path)
            self.assertNotIn(token,path.read_text())
            self.assertNotIn('Teste',path.read_text())
            restore(e,json.loads(path.read_text()))
            self.assertEqual(e.db.execute('SELECT count(*) FROM custom').fetchone()[0],1)
            self.assertIsNone(e.db.execute('SELECT * FROM checkpoint').fetchone())

    def test_capacity_and_old_tickets(self):
        e=self.e
        e.create('o',{})
        for i in range(24):
            key=e.join(dict(name='Cliente '+str(i),pin=e.r['pin']))
        with self.assertRaises(ValueError):
            e.join(dict(name='Outro',pin=e.r['pin']))
        e.r=None
        e.create('o',{})
        with self.assertRaises(PermissionError):
            e.player(key)


class PartyWithCore(unittest.TestCase):
    def test_owner_revocation_and_player_isolation(self):
        import secrets
        from backend.core_v2.identity import IdentityService
        from backend.core_v2.server import create_app as create_core

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        identity = IdentityService(Path(tmp.name) / 'identity.sqlite')
        password = secrets.token_urlsafe(24)
        identity.bootstrap(password, secrets.token_urlsafe(24))
        core = create_core(identity).test_client()

        def forward(path, method, body, token):
            reply = core.open('/api/v2/'+path, method=method, data=body,
                              content_type='application/json', headers={'Authorization': token})
            return reply.status_code, reply.data

        web = create_app('adega.home.arpa', forward=forward, party=':memory:').test_client()
        origin = 'https://adega.home.arpa:9445'

        def post(path, token='', **body):
            return web.post('/api/'+path, base_url=origin, json=body,
                            headers={'Origin': origin, 'Authorization': token})

        login = post('v2/auth/login', account='owner', password=password, device_label='Party test')
        self.assertEqual(login.status_code, 200)
        self.assertNotIn('device_credential', login.json)
        owner = 'Bearer '+login.json['access_token']
        room = post('party/host', owner, command='create').json
        player = 'Party '+post('party/join', name='Ana', pin=room['pin']).json['token']
        self.assertEqual(post('v2/control/acquire', player).status_code, 400)
        self.assertEqual(post('party/host', player, command='state').status_code, 403)
        self.assertIn(post('v2/auth/logout', owner).status_code, (200, 204))
        self.assertEqual(post('party/host', owner, command='next', room=room['room'], step=room['step']).status_code, 403)
        self.assertEqual(post('party/state', player).json['phase'], 'lobby')


class TelevisionApproval(unittest.TestCase):
    def test_expiry_rejection_and_unauthorised_access(self):
        from unittest.mock import patch
        def forward(path, method, data, token):
            return 200,b'{"role":"OWNER","account_id":7}'
        app=create_app('localhost', forward=forward, party=':memory:', address='127.0.0.1')
        client=app.test_client()
        origin='https://localhost:9445'
        def post(op, data):
            headers={'Origin': origin}
            if op=='host':
                headers['Authorization']='Bearer owner'
            return client.post('/api/party/'+op,base_url=origin,json=data,headers=headers)
        new=dict(command='create',game='quiz',rounds=1,difficulty='Todas',category='Todas',teams=False)
        self.assertEqual(post('tv',dict(new,command='history')).status_code,400)
        self.assertEqual(post('tv',dict(new,role='OWNER')).status_code,400)
        with patch('afterhours.api.time.monotonic',return_value=100):
            first=post('tv',new).json
            self.assertEqual(first['phase'],'idle')
            self.assertEqual(post('tv',new).status_code,400)
        with patch('afterhours.api.time.monotonic',return_value=146):
            self.assertEqual(post('host',dict(command='approve',proposal=first['proposal'])).status_code,400)
            second=post('tv',new).json
            self.assertNotEqual(second['proposal'],first['proposal'])
            self.assertEqual(post('host',dict(command='reject',proposal=second['proposal'])).json,{'phase':'idle','display':False})
            self.assertEqual(post('host',dict(command='approve',proposal=second['proposal'])).status_code,400)
