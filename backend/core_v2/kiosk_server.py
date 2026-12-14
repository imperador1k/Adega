"""Opt-in bridge pilot: owner database, no owner desktop access, loopback only."""
import argparse
import os
import pwd
from pathlib import Path
from .identity import IdentityService, ApiError
from .control import ControlManager, enable_guest_remote
from .watchdog import LeaseWatchdog
from .server import create_app
from .ws_input import running_input
from .kiosk_bridge import KioskAdapter


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', type=Path, required=True)
    args = p.parse_args()
    if os.getuid() != pwd.getpwnam('imperador1k').pw_uid or os.getuid() == 0:
        p.error('Run as imperador1k, never sudo.')
    os.umask(0o077)
    for key in ('DISPLAY','XAUTHORITY','WAYLAND_DISPLAY'):
        os.environ.pop(key,None)
    if not args.db.is_file():
        p.error('Existing database required; do not initialise a new one.')
    adapter = KioskAdapter()
    try:
        adapter.preflight()
    except ApiError as exc:
        p.error(exc.code + ': start the ADEGA kiosk launcher first.')
    service = IdentityService(args.db)
    enable_guest_remote(service)
    control = ControlManager(service)
    control.reset_on_startup()
    watchdog = LeaseWatchdog(control).start()
    app = create_app(service,adapter,websocket=True)
    # Keep the existing API version expected by the installed Android client.
    @app.get('/api/v2/kiosk/health')
    def bridge_health():
        adapter.preflight()
        return {'status':'ok','target':'adega-kiosk','bridge':True}
    try:
        with running_input(service,adapter):
            app.run(host='127.0.0.1',port=8766,debug=False,use_reloader=False)
    finally:
        watchdog.close()
        control.reset_on_startup()

if __name__ == '__main__':
    main()
