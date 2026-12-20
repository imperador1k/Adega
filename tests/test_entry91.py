import os,time,subprocess,sys,socket,tempfile,json,unittest
from pathlib import Path
from update.transaction import Store
from update import client
from unittest.mock import patch

class Entry(unittest.TestCase):
    def test_real_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            store=Store(root)
            store.save(dict(slots={'a':dict(versions={})},active='a',status='READY',channel='stable',mode='download',high=0,history=[],last=0,next=0))
            # Only replace machine-specific identity and paths in the child.
            (root/'sitecustomize.py').write_text("""import os,time,pwd,types,pathlib
pwd.getpwnam=lambda name:types.SimpleNamespace(pw_uid=os.getuid())
""")
            import shutil
            shutil.copytree('update',root/'update')
            code=root/'update/agent.py'
            code.write_text(code.read_text().replace('/opt/adega-update/runtime',tmp))
            env=dict(os.environ,LAB=tmp,PYTHONPATH=tmp+os.pathsep+str(Path.cwd()))
            with socket.socket(socket.AF_UNIX) as server:
                server.bind(tmp+'/sock')
                server.listen()
                env['FD']=str(server.fileno())
                for attempt in range(2):
                    with subprocess.Popen(['bash','-c','eval "exec 3<&$FD"; exec "$0" -B -m update.agent',sys.executable],pass_fds=(server.fileno(),),cwd=root,env=env) as proc:
                        try:
                            with socket.socket(socket.AF_UNIX) as c:
                                c.settimeout(10)
                                c.connect(tmp+'/sock')
                                c.sendall(b'{"action":"status"}')
                                self.assertEqual(json.loads(c.recv(4096))['status'],'READY')
                            if attempt==0:self.assertEqual(proc.wait(timeout=20),0)
                        finally:proc.terminate()
            (root/'maintenance').touch()
            subprocess.run([sys.executable,'-B','-m','update.agent','recover'],cwd=root,env=env,check=True)
            self.assertFalse((root/'maintenance').exists())
            with socket.socket() as unused:
                unused.bind(('127.0.0.1',0))
                (root/'config.json').write_text(json.dumps(dict(origin='https://127.0.0.1:'+str(unused.getsockname()[1]),hours=[4,5])))
                subprocess.run([sys.executable,'-B','-m','update.agent','timer'],cwd=root,env=env,check=True)
            self.assertEqual(store.read()['status'],'OFFLINE')
            self.assertGreater(store.read()['next'],time.time())
            with patch('update.client.fetch',side_effect=ValueError('EMPTY')):
                client.check(store,{'origin':'https://localhost'},None,manual=True)
            self.assertEqual(store.read()['status'],'EMPTY')
