"""Loopback development API. Simulation by default; explicit X11 pilot only."""
import argparse
import getpass
import os
from contextlib import nullcontext
from pathlib import Path
from .identity import IdentityService, ApiError
from .control import ControlManager
from .remote import RemoteEngine
from .watchdog import LeaseWatchdog
from .linux_adapter import LinuxAdapter
from .social import SocialService
from .music_catalog import MusicCatalog, authorized_search


def create_app(service, adapter=None, websocket=False):
    from flask import Flask, request, jsonify
    from werkzeug.exceptions import HTTPException
    social=SocialService(service,adapter)
    catalog=MusicCatalog()
    control=ControlManager(service)
    remote=RemoteEngine(control, adapter)
    app=Flask(__name__)
    app.config['MAX_CONTENT_LENGTH']=8192
    @app.after_request
    def headers(response):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        return response
    @app.errorhandler(ApiError)
    def api_error(exc):
        return jsonify(error={'code':exc.code,**exc.details}),exc.status
    @app.errorhandler(HTTPException)
    def http_error(exc):
        return jsonify(error={'code':f'HTTP_{exc.code}'}),exc.code
    def token():
        value=request.headers.get('Authorization','')
        return value[7:] if value.startswith('Bearer ') else None
    @app.get('/api/v2/health')
    def health(): return jsonify(status='ok',music_catalog=True,trusted_device_resume=True,social=True,guest_delegation=True,guest_remote=getattr(service,'guest_remote_enabled',False),version='0.6-dev' if websocket else '0.5-dev',input_transport='websocket' if websocket else 'rest',scope='identity-control-linux-pilot' if adapter is not None else 'identity-control-preview',mode='linux-pilot' if adapter is not None else 'simulation')
    @app.post('/api/v2/auth/login')
    def login(): return jsonify(service.login(request.get_json()))
    @app.get('/api/v2/auth/me')
    def me(): return jsonify(service.me(token()))
    @app.post('/api/v2/auth/resume')
    def resume(): return jsonify(service.resume(request.get_json()))
    @app.post('/api/v2/auth/logout')
    def logout():
        service.logout(token()); return '',204
    @app.get('/api/v2/audit')
    def audit(): return jsonify(events=service.audit_history(token()))
    @app.get('/api/v2/status')
    def status(): return jsonify(control.status(token()))
    @app.post('/api/v2/control/acquire')
    def acquire(): return jsonify(control.acquire(token()))
    @app.post('/api/v2/control/heartbeat')
    def heartbeat(): return jsonify(control.heartbeat(token(),request.get_json()))
    @app.post('/api/v2/control/release')
    def release(): return jsonify(control.release(token(),request.get_json()))
    @app.post('/api/v2/actions')
    def actions(): return jsonify(remote.execute(token(),request.get_json()))
    @app.get('/api/v2/social')
    def social_state(): return jsonify(social.snapshot(token()))
    @app.post('/api/v2/social/start')
    def social_start(): return jsonify(social.start(token(),request.get_json()))
    @app.post('/api/v2/social/host')
    def social_host(): return jsonify(social.host_action(token(),request.get_json()))
    @app.post('/api/v2/social/request')
    def social_request(): return jsonify(social.request_access(request.get_json()))
    @app.post('/api/v2/social/redeem')
    def social_redeem(): return jsonify(social.redeem(request.get_json()))
    @app.post('/api/v2/social/guest/logout')
    def social_logout():
        social.guest_logout(token()); return '',204
    @app.post('/api/v2/social/music')
    def social_music(): return jsonify(social.music(token(),request.get_json()))
    @app.post('/api/v2/social/guest/action')
    def guest_action(): return jsonify(social.guest_action(token(),request.get_json()))
    @app.post('/api/v2/social/catalog/search')
    def catalog_search(): return jsonify(authorized_search(social,catalog,token(),request.get_json()))
    return app

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('command',choices=['init','serve']); parser.add_argument('--db',type=Path,default=Path.home()/'.adega-dev'/'identity.sqlite3'); parser.add_argument('--linux-pilot',action='store_true'); parser.add_argument('--websocket',action='store_true'); args=parser.parse_args()
    if args.websocket and args.command != 'serve': parser.error('--websocket requires serve')
    if args.linux_pilot and args.command != 'serve': parser.error('--linux-pilot requires serve')
    if os.name=='posix': os.umask(0o077)
    service=IdentityService(args.db)
    if args.command=='init':
        if args.db.exists(): parser.error('Database already exists; refusing overwrite.')
        owner=getpass.getpass('Owner password: '); admin=getpass.getpass('Admin password: ')
        if owner!=getpass.getpass('Confirm Owner password: ') or admin!=getpass.getpass('Confirm Admin password: '): parser.error('Passwords do not match.')
        service.bootstrap(owner,admin); print('Development database created:',args.db)
    else:
        if not args.db.is_file(): parser.error('Run init first.')
        adapter=None
        if args.linux_pilot:
            adapter=LinuxAdapter()
            try: adapter.preflight()
            except ApiError as exc: parser.error(exc.code)
        control=ControlManager(service)
        control.reset_on_startup()
        watchdog=LeaseWatchdog(control).start()
        try:
            from .ws_input import running_input
            with (running_input(service,adapter) if args.websocket else nullcontext()):
                create_app(service,adapter,websocket=args.websocket).run(host='127.0.0.1',port=8766,debug=False,use_reloader=False)
        finally:
            watchdog.close()
            control.reset_on_startup()
if __name__=='__main__': main()
