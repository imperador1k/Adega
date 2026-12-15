"""Private LAN pilot TLS gateway. Only forwards to the two loopback ADEGA ports."""
import argparse
import asyncio
import ipaddress
import json
import os
from pathlib import Path
import ssl
import subprocess
import tempfile

PORTS = ((9443, 8766), (9444, 8767))
DEFAULT_DIR = Path.home() / '.adega-identity-tls'
SERVER_NAME = "adega.home.arpa"


def private_host(value):
    addr = ipaddress.IPv4Address(value)
    if not any(addr in ipaddress.IPv4Network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise ValueError('Use an RFC1918 private IPv4 address.')
    return str(addr)


def init(directory):
    host = SERVER_NAME
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    def run(*args):
        subprocess.run(['openssl', *map(str,args)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    # CA key is temporary and never distributed; a new CA is required for rotation.
    with tempfile.TemporaryDirectory(dir=directory) as work:
        work = Path(work)
        ca_key = work/'ca.key'
        csr = work/'server.csr'
        ext = work/'ext.cnf'
        ext.write_text(f'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:{host}\n', encoding='ascii')
        run('req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','730','-subj','/CN=ADEGA Local Pilot CA','-addext','basicConstraints=critical,CA:TRUE,pathlen:0','-addext','keyUsage=critical,keyCertSign,cRLSign','-keyout',ca_key,'-out',directory/'ca.pem')
        run('req','-new','-newkey','rsa:2048','-nodes','-subj',f'/CN={host}','-keyout',directory/'server.key','-out',csr)
        run('x509','-req','-in',csr,'-CA',directory/'ca.pem','-CAkey',ca_key,'-CAserial',work/'serial','-CAcreateserial','-days','365','-sha256','-extfile',ext,'-out',directory/'server.pem')
    (directory/'host.json').write_text(json.dumps({'name':host}),encoding='ascii')
    print('Public CA:',directory/'ca.pem')
    print('Keep server.key private. Certificate valid for 365 days.')


def tls_context(directory):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(directory/'server.pem',directory/'server.key')
    return ctx


class Gateway:
    def __init__(self, maximum=24):
        self.active = 0
        self.maximum = maximum

    async def forward(self, reader, writer, target):
        if self.active >= self.maximum:
            writer.close()
            return
        self.active += 1
        upstream = None
        tasks = []
        try:
            remote, upstream = await asyncio.wait_for(asyncio.open_connection('127.0.0.1', target), 3)
            async def pump(source, dest):
                while True:
                    data = await asyncio.wait_for(source.read(16384), 90)
                    if not data: return
                    dest.write(data)
                    await asyncio.wait_for(dest.drain(), 10)
            tasks = [asyncio.create_task(pump(reader,upstream)), asyncio.create_task(pump(remote,writer))]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except (OSError, TimeoutError):
            pass
        finally:
            for task in tasks: task.cancel()
            if tasks: await asyncio.gather(*tasks, return_exceptions=True)
            for stream in (upstream,writer):
                if stream is not None: stream.close()
            for stream in (upstream,writer):
                if stream is not None:
                    try: await asyncio.wait_for(stream.wait_closed(), 2)
                    except (OSError, TimeoutError): pass
            self.active -= 1

    async def listen(self, host, port, target, context):
        return await asyncio.start_server(lambda r,w: self.forward(r,w,target), host, port, ssl=context, ssl_handshake_timeout=5, ssl_shutdown_timeout=2, backlog=32)


async def serve(host,directory):
    host = private_host(host)
    if json.loads((directory/'host.json').read_text())['name'] != SERVER_NAME:
        raise ValueError('Invalid ADEGA identity directory.')
    ctx = tls_context(directory)
    gateway = Gateway()
    servers=[]
    try:
        for port,target in PORTS:
            servers.append(await gateway.listen([host, "127.0.0.1"],port,target,ctx))
        print(f'ADEGA HTTPS {host}:9443 | WSS {host}:9444',flush=True)
        await asyncio.gather(*(s.serve_forever() for s in servers))
    finally:
        for server in servers: server.close()
        await asyncio.gather(*(s.wait_closed() for s in servers))


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['init','serve'])
    parser.add_argument('--host',type=private_host)
    parser.add_argument('--dir',type=Path,default=DEFAULT_DIR)
    args=parser.parse_args()
    if args.command=='init': init(args.dir)
    else:
        if not args.host: parser.error('serve requires --host')
        try: asyncio.run(serve(args.host,args.dir))
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
