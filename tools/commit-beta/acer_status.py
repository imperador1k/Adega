"""Configure the existing Beta agent through its maintenance socket only."""
import json
import os
import socket
import struct
import subprocess
import time
from pathlib import Path

ROOT = Path('/opt/adega-update/runtime')


def request(action):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(8)
        client.connect(str(ROOT / 'updates.sock'))
        if struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != os.getuid():
            raise SystemExit('Agente desconhecido.')
        client.sendall(json.dumps(dict(action=action)).encode())
        reply = json.loads(client.makefile('rb').readline(65536))
        if reply.get('summary', '').startswith('Operação em curso'):
            raise SystemExit('Operação em curso. Aguarda antes de repetir.')


def read():
    return json.loads((ROOT / 'state.json').read_bytes())


def configure():
    s = read()
    if (s['channel'] != 'beta' or 'pending' in s or s['status'] in
            ('REPAIR', 'RECOVERED', 'HELD', 'DEFER', 'DOWNLOAD', 'BUSY')
            or s.get('defer', 0) > time.time()):
        raise SystemExit(f"Verifica o agente antes de avançar · {s['channel']} · {s['status']}")
    if s['mode'] != 'auto':
        request('auto')
        for _ in range(40):
            time.sleep(.25)
            s = read()
            if s['mode'] == 'auto':
                break
        else:
            raise SystemExit('Não foi possível confirmar o modo automático.')
    if s['high'] < 2 and s['status'] != 'STAGED':
        previous = s
        request('fetch')
        for _ in range(240):
            time.sleep(.25)
            s = read()
            if s != previous and s['status'] not in ('DOWNLOAD', 'OFFER'):
                break
    return s


if __name__ == '__main__':
    if not os.getuid() or ROOT.stat().st_uid != os.getuid():
        raise SystemExit('Usa a conta de manutenção.')
    s = configure()
    version = s['slots'][s['active']]['versions']['os']
    print('Componentes:', s['slots'][s['active']]['versions'])
    print(f"OS {version} · {s['channel']} · {s['mode']} · {s['status']} · sequência instalada {s['high']}")
    if s['status'] == 'STAGED':
        print('Preparada para instalar:', s.get('offered'))
    print('Dispositivos js:', len(list(Path('/dev/input').glob('js[0-9]*'))))
    try:
        rows = subprocess.check_output(
            ['flatpak', 'list', '--system', '--app', '--columns=application,version'],
            text=True, timeout=6, stderr=subprocess.DEVNULL).splitlines()
        found = [line for line in rows if line.split()[:1] == ['net.pcsx2.PCSX2']]
        print('PCSX2:', found or 'Ausente da lista Flatpak do sistema')
    except (OSError, subprocess.SubprocessError):
        print('Não foi possível confirmar o PCSX2 do sistema.')
    if s['high'] < 2 and s['status'] != 'STAGED':
        print('RC10 por confirmar. Consulta o estado das atualizações na ADEGA.')
