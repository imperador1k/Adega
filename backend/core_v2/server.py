"""Development API, explicitly bound to loopback. No control commands."""
import argparse
import getpass
import os
from pathlib import Path
from .identity import IdentityService, ApiError


def create_app(service):
    from flask import Flask, request, jsonify
    from werkzeug.exceptions import HTTPException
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
    def health(): return jsonify(status='ok',version='0.2-dev',scope='identity-only')
    @app.post('/api/v2/auth/login')
    def login(): return jsonify(service.login(request.get_json()))
    @app.get('/api/v2/auth/me')
    def me(): return jsonify(service.me(token()))
    @app.post('/api/v2/auth/logout')
    def logout():
        service.logout(token()); return '',204
    @app.get('/api/v2/audit')
    def audit(): return jsonify(events=service.audit_history(token()))
    return app

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('command',choices=['init','serve']); parser.add_argument('--db',type=Path,default=Path.home()/'.adega-dev'/'identity.sqlite3'); args=parser.parse_args()
    if os.name=='posix': os.umask(0o077)
    service=IdentityService(args.db)
    if args.command=='init':
        if args.db.exists(): parser.error('Database already exists; refusing overwrite.')
        owner=getpass.getpass('Owner password: '); admin=getpass.getpass('Admin password: ')
        if owner!=getpass.getpass('Confirm Owner password: ') or admin!=getpass.getpass('Confirm Admin password: '): parser.error('Passwords do not match.')
        service.bootstrap(owner,admin); print('Development database created:',args.db)
    else:
        if not args.db.is_file(): parser.error('Run init first.')
        create_app(service).run(host='127.0.0.1',port=8766,debug=False,use_reloader=False)
if __name__=='__main__': main()
