"""Restart the opt-in web pilot when the primary private IPv4 or TLS files change."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from .autonomous import lan_address, stop_child

NAME = 'adega-connect.duckdns.org'
BASE = Path(__file__).resolve().parents[1]
CERT = Path.home()/'.adega-web-tls/fullchain.pem'
KEY = CERT.with_name('server.key')

def state(address, cert=CERT, key=KEY):
    if not address:
        return None
    try:
        # Never copy secrets or log their contents.
        files = tuple((p.stat().st_ino,p.stat().st_mtime_ns,p.stat().st_size) for p in (cert,key))
        if not all(item[2] for item in files):
            return None
        return (address, files)
    except OSError:
        return None

def command(address):
    return [sys.executable,'-m','deployment.web_remote','--host',address,
            '--name',NAME,'--port','9445','--cert',str(CERT),'--key',str(KEY)]

def main():
    if os.getuid()==0:
        raise SystemExit('Executar sem sudo.')
    running=True
    def stop(*_):
        nonlocal running
        running=False
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    child=None
    current=None
    print('ADEGA Remote Web: a aguardar IPv4 privado e certificado.',flush=True)
    try:
        while running:
            desired=state(lan_address())
            if child is not None and (desired!=current or child.poll() is not None):
                stop_child(child)
                child=None
                current=None
            if child is None and desired is not None and running:
                print('ADEGA Remote Web: a iniciar em '+desired[0],flush=True)
                child=subprocess.Popen(command(desired[0]),cwd=BASE)
                current=desired
            time.sleep(3)
    finally:
        if child is not None:
            stop_child(child)
if __name__=='__main__':
    main()
