from pathlib import Path
import tempfile,secrets,subprocess,threading,ssl,logging,json,http.client,sys
from backend.core_v2.server import create_app
from backend.core_v2.identity import IdentityService
from deployment.web_remote import create_app as web
from werkzeug.serving import make_server
logging.getLogger('werkzeug').setLevel(logging.ERROR)
with tempfile.TemporaryDirectory() as t:
    cert=t+'/cert.pem'
    key=t+'/key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost','-keyout',key,'-out',cert],check=True,capture_output=True)
    s=IdentityService(Path(t)/'id')
    secret=secrets.token_urlsafe(24)
    s.bootstrap(secret,secrets.token_urlsafe(24))
    for srv in [make_server('127.0.0.1',8766,create_app(s),threaded=True),make_server('127.0.0.1',9445,web('localhost',party=Path(t)/'party',address='127.0.0.1'),threaded=True,ssl_context=(cert,key))]:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
    def call(op,body=None,auth=''):
        con=http.client.HTTPSConnection('localhost',9445,context=ssl.create_default_context(cafile=cert),timeout=4)
        con.request('GET' if body is None else 'POST','/api/'+op,json.dumps(body) if body is not None else None,headers={'Content-Type':'application/json','Authorization':auth,'Origin':'https://localhost:9445'})
        r=con.getresponse()
        assert r.status==200,(op,r.status)
        return json.loads(r.read())
    token=call('v2/auth/login',dict(account='owner',device_label='Ensaio',password=secret))['access_token']
    print(token,flush=True)
    for line in sys.stdin:
        data=json.loads(line)
        result=call('party/'+data['op'],None if data['op']=='catalog' else data['body'],data.get('auth',''))
        if data['op']=='join':
            assert call('party/screen')['players'][0]['name']=='Miguel'
        print(json.dumps(result),flush=True)
