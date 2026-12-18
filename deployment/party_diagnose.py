"""Read-only network checks. Never print a room PIN, IP, token or response body."""
import http.client
import json
import socket
import ssl
import subprocess
from deployment.autonomous import lan_address

HOST='adega-connect.duckdns.org'
PORT=9445

def probe(address, path):
    with socket.create_connection((address,PORT), timeout=4) as raw:
        with ssl.create_default_context().wrap_socket(raw,server_hostname=HOST) as tls:
            tls.sendall(f'GET {path} HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nConnection: close\r\n\r\n'.encode())
            with http.client.HTTPResponse(tls) as response:
                response.begin()
                print(path, tls.version(), response.status)
                if response.status!=200:
                    return False
                if path=='/after/':
                    return b'/after/play.js' in response.read(8192)
                data=json.loads(response.read(65536))
                return bool(data.get('games')) if path.endswith('catalog') else 'phase' in data

def main():
    for unit in ('adega-remote-web','adega-kiosk-core','adega-kiosk-tls','adega-discovery'):
        print(unit,flush=True)
        subprocess.run(['systemctl','--user','is-active',unit])
    ip=lan_address()
    if not ip:
        raise SystemExit('Sem uma rota privada inequívoca.')
    try:
        dns={x[4][0] for x in socket.getaddrinfo(HOST,PORT,type=socket.SOCK_STREAM)}=={ip}
    except OSError:
        dns=False
    print('DNS no Acer coincide com o IPv4 privado:',dns)
    try:
        results=[probe(ip,p) for p in ('/after/','/api/party/catalog','/api/party/screen')]
    except ssl.SSLCertVerificationError as err:
        raise SystemExit('Certificado público: '+err.verify_message)
    except (OSError,ValueError,http.client.HTTPException) as err:
        raise SystemExit('Falha HTTPS na porta 9445: '+type(err).__name__)
    if not all(results) or not dns:
        raise SystemExit('Rever DNS e ativação do motor. Testar também no telefone.')
    print('Leituras locais OK. Verificar os telefones e o WSS separadamente.')

if __name__=='__main__':
    main()
