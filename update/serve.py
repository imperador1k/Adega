"""Optional owner workstation HTTPS mirror. Only signed pointers and addressed blobs."""
import argparse,ipaddress,os,re,ssl,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

def lan(host):
    return any(ipaddress.ip_address(host) in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

class Files(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if not lan(self.client_address[0]) or not re.fullmatch('/(beta|stable)/(manifest[.]json|[a-f0-9]{64}[.]zip)',self.path):
            return self.send_error(404)
        path=self.server.directory/self.path[1:]
        if not path.is_file() or path.resolve()!=path:return self.send_error(404)
        with path.open('rb') as f:
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Type','application/json' if path.suffix=='.json' else 'application/zip')
            self.send_header('Content-Length',str(os.fstat(f.fileno()).st_size))
            self.end_headers()
            shutil.copyfileobj(f,self.wfile)

def main():
    parser=argparse.ArgumentParser()
    for key in ('directory','certificate','tls_key'):parser.add_argument(key,type=Path)
    parser.add_argument('--bind',required=True)
    opt=parser.parse_args()
    if not lan(opt.bind):raise SystemExit('É necessário um endereço privado da estação de publicação.')
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(opt.certificate,opt.tls_key)
    with ThreadingHTTPServer((opt.bind,9446),Files) as srv:
        srv.directory=opt.directory.resolve()
        srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
        srv.serve_forever()

if __name__=='__main__':main()
