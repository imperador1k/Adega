"""Run via python -IB - [--install] over SSH. No state edits or service restarts."""
import json
import os
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/opt/adega-update/runtime')
PIN = 'bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58'
DIGEST = 'a51235bfec6c8ea961fdc4fe14647bb7dc2ab0d0d208ad9b5e8ddde3c2d3b72d'
ZIP = '6cbca41cf9ae7d8f2c4acdddb7a886ba3f6e3c6224cdc17ee015c528532b9503'
TARGET = 'release-2-' + ZIP[:16]
VERSION = '1.0-rc10'
URL = 'https://adega-site-kappa.vercel.app/updates/beta/'


def need(ok, reason):
    if not ok:
        raise SystemExit(reason)


def state():
    return json.loads((ROOT / 'state.json').read_bytes())


def eligible(s):
    need(s['channel'] == 'beta' and s['high'] == 1 and
         s['status'] == 'STAGED' and 'pending' not in s and
         s.get('defer', 0) <= time.time() and s.get('offered') == VERSION and
         s.get('candidate') == DIGEST and s['seen']['digest'] == DIGEST and
         s['seen']['sequence'] == 2 and
         s['slots'][s['active']]['versions']['os'] == '1.0-rc9.1',
         'Estado diferente do previsto. Nenhuma instalação pedida.')


def submit():
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(10)
        c.connect(str(ROOT / 'updates.sock'))
        need(struct.unpack('3i', c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
             == os.getuid(), 'Agente desconhecido')
        c.sendall(json.dumps(dict(action='install', candidate=DIGEST)).encode())
        reply = json.loads(c.makefile('rb').readline(65536))
        print('Resposta inicial:', reply['summary'], flush=True)


def main():
    need(sys.argv[1:] in ([], ['--install']), 'Apenas --install é aceite.')
    need(os.getuid() != 0 and ROOT.stat().st_uid == os.getuid(), 'Usa a conta de manutenção.')
    sys.path.insert(0, str(Path.home() / '.local/share/adega-update'))
    from update.agent import tv, Machine
    from update.bundle import authenticate, sha
    from update.client import fetch
    s = state()
    print(s['status'], s['active'], s['slots'][s['active']]['versions'], flush=True)
    pub = ROOT / 'release.pem'
    need(sha(pub.read_bytes()) == PIN, 'Chave inesperada')
    if s['active'] != TARGET:
        eligible(s)
        env = fetch(URL + 'manifest.json', 160000)
        need(sha(env) == DIGEST and env == (ROOT / 'manifest').read_bytes(),
             'O manifesto publicado mudou. Reavaliar a Beta.')
        m = authenticate(env, pub, 'beta')
        need(m['parts'] == ['os'] and m['version'] == VERSION and m['sequence'] == 2
             and m['sha256'] == ZIP and m['size'] == 1255199, 'Publicação inesperada')
        cached = ROOT / 'candidate'
        need(cached.stat().st_size == m['size'] and sha(cached.read_bytes()) == ZIP
             and sha(fetch(URL + ZIP + '.zip', m['size'])) == ZIP, 'ZIP divergente')
        print('Assinatura, validade, ZIP publicado e cópia local verificados.', flush=True)
        if not sys.argv[1:]:
            return
        Machine(auto=False).safe()  # Explicit request, same guard as the Remote.
        eligible(state())
        submit()
        for _ in range(120):
            time.sleep(1)
            s = state()
            if 'pending' not in s and s['status'] not in ('STAGED', 'SWITCH'):
                break
    need('pending' not in s and s['active'] == TARGET and s['high'] == 2
         and os.readlink(ROOT / 'current') == TARGET
         and s['slots'][TARGET]['versions']['os'] == VERSION,
         'Instalação não confirmada. Estado: ' + s['status'])
    need(tv()['version'] == TARGET, 'A sessão GTK ainda não confirmou a RC10')
    for modul in ('screen', 'ps2', 'ps2_art', 'ps2_pad'):
        path = 'tv/adega_ui/' + modul + '.py'
        need(sha((ROOT / TARGET / path).read_bytes()) == s['slots'][TARGET]['files'][path],
             'Integridade: ' + path)
    for service in ('adega-kiosk-core', 'adega-kiosk-tls', 'adega-discovery',
                    'adega-remote-web', 'adega-update.socket', 'adega-update.timer'):
        subprocess.run(['systemctl', '--user', 'is-active', '--quiet', service], check=True)
    print('GTK RC10 confirmado, módulos PS2 verificados, serviços ativos.')
    print('Confirma na televisão: Jogar → PlayStation 2.')


if __name__ == '__main__':
    main()
