from .agent import ROOT,Store
from .transaction import atomic
import os

def recover(store):
    with store.lock():
        s=store.read()
        if 'pending' in s:
            old=s['pending']['old']
            store.verify(s,old)
            store.point(old)
            atomic(store.root/'reload',old.encode(),0o644)
            store.log(s,'RECOVERED')
        store.verify(s,s['active'])
        if os.readlink(store.root/'current')!=s['active']:store.point(s['active'])
        (store.root/'maintenance').unlink(missing_ok=True)

if __name__=='__main__':recover(Store(ROOT))
