import os,subprocess,sys,socket,tempfile,json,unittest
from pathlib import Path
from update.transaction import Store
from update import client
from unittest.mock import patch

class Entry(unittest.TestCase):
    def test_real_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            store=Store(root)
            store.save(dict(slots={'a':dict(versions={})},active='a',status='READY',channel='stable',mode='download',history=[],last=0,next=0))
            # Only replace machine-specific identity and paths in the child.
            (root/'sitecustomize.py').write_text("""import os,pwd,types,pathlib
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
                with subprocess.Popen(['bash','-c','eval "exec 3<&$FD"; exec "$0" -B -m update.agent',sys.executable],pass_fds=(server.fileno(),),cwd=root,env=env) as proc:
                    try:
                        with socket.socket(socket.AF_UNIX) as c:
                            c.settimeout(4)
                            c.connect(tmp+'/sock')
                            c.sendall(b'{"action":"status"}')
                            self.assertEqual(json.loads(c.recv(4096))['status'],'READY')
                    finally:proc.terminate()
            (root/'maintenance').touch()
            subprocess.run([sys.executable,'-B','-m','update.agent','recover'],cwd=root,env=env,check=True)
            self.assertFalse((root/'maintenance').exists())
            with patch('update.client.fetch',side_effect=ValueError('EMPTY')):
                client.check(store,{'origin':'https://localhost'},None)
            self.assertEqual(store.read()['status'],'EMPTY')
