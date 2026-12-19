"""Owner workstation only. Sign the reviewed digest and promote the pointer last."""
import argparse,base64,json,subprocess,tempfile,time
from pathlib import Path
from .bundle import sha,require,encode,authenticate,unpack
from .transaction import atomic

def sign(folder,key,pub,approved,output,channel):
    raw=(folder/'unsigned.json').read_bytes()
    require(sha(raw)==approved,'APPROVAL')
    manifest=json.loads(raw)
    require(manifest['channel']==channel and channel in ('stable','beta'),'CHANNEL')
    artifact=folder/(manifest['sha256']+'.zip')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'message'
        path.write_bytes(raw)
        sig=subprocess.check_output(['openssl','pkeyutl','-sign','-inkey',str(key),'-rawin','-in',str(path)])
        envelope=encode(dict(manifest=base64.b64encode(raw).decode(),signature=base64.b64encode(sig).decode()))
        m=authenticate(envelope,pub,channel)
        unpack(artifact,m,Path(tmp)/'test')
    base=output/channel
    base.mkdir(exist_ok=True,parents=True)
    pointer=base/'manifest.json'
    if pointer.exists():
        old=json.loads(base64.b64decode(json.loads(pointer.read_bytes())['manifest']))
        require(m['sequence']>old['sequence'],'REPLAY')
    data=artifact.read_bytes()
    require(sha(data)==m['sha256'])
    atomic(base/artifact.name,data)
    require(sha((base/artifact.name).read_bytes())==m['sha256'])
    atomic(pointer,envelope)
    return envelope

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('folder','key','pub','output'):p.add_argument(arg,type=Path)
    p.add_argument('--approve',required=True)
    p.add_argument('--channel',required=True)
    a=p.parse_args()
    sign(a.folder,a.key,a.pub,a.approve,a.output,a.channel)
