"""Opt-in local HTTPS web remote pilot. No changes to the native API or database."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import ssl
import urllib.error
import urllib.request
from flask import Flask, request, Response, send_from_directory

ROOT = Path(__file__).resolve().parents[1] / "web_remote"
API = {
    "health": "GET", "kiosk/health": "GET", "auth/login": "POST",
    "auth/logout": "POST", "status": "GET", "control/acquire": "POST",
    "control/heartbeat": "POST", "control/release": "POST", "actions": "POST",
    "social": "GET", "social/start": "POST", "social/host": "POST",
    "social/request": "POST", "social/redeem": "POST", "social/guest/logout": "POST",
    "social/music": "POST", "social/guest/action": "POST",
}
FILES = {"index.html", "app.js", "style.css", "manifest.webmanifest", "arch.svg"}
PUBLIC = {"health", "kiosk/health", "auth/login", "social/request", "social/redeem"}
PRIVATE = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
MAX_REPLY = 262144
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def upstream(path, method, data, token):
    headers = {"Accept":"application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = token
    req = urllib.request.Request("http://127.0.0.1:8766/api/v2/" + path,
                                 data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        try:
            response = opener.open(req, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            status = response.code
            if status == 204:
                return status, b""
            if not (200 <= status < 300 or 400 <= status < 600):
                raise ValueError("Unexpected response")
            body = response.read(MAX_REPLY + 1)
            if len(body) > MAX_REPLY:
                raise ValueError("Response too large")
            parsed = json.loads(body)
            if not isinstance(parsed, dict):
                raise ValueError("Invalid response")
            return status, body
    except (OSError, ValueError):
        return 503, b'{"error":{"code":"CORE_UNAVAILABLE"}}'

def create_app(name, port=9445, forward=upstream, party=None, address=None):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 8192
    authority = f"{name}:{port}"
    origin = "https://" + authority

    def error(code, status):
        return Response(json.dumps({"error":{"code":code}}),status=status,mimetype="application/json")

    @app.before_request
    def guard():
        if request.host != authority or not request.is_secure:
            return error("INVALID_ORIGIN",403)
        if request.headers.get("Origin") not in (None,origin):
            return error("INVALID_ORIGIN",403)
        if request.headers.get("Sec-Fetch-Site") in ("cross-site","same-site") and request.path.startswith("/api/"):
            return error("INVALID_ORIGIN",403)
        if request.method == "POST" and request.headers.get("Origin") != origin:
            return error("INVALID_ORIGIN",403)
        versioned = (request.method=="GET" and request.path in ("/after/play.js","/after/party.css","/app.js","/style.css")
                     and re.fullmatch(rb"v=[a-f0-9]{1,16}",request.query_string))
        if request.query_string and not versioned:
            return error("INVALID_REQUEST",400)

    @app.after_request
    def security(response):
        # Some WebKit versions need the WSS scheme explicitly in connect-src.
        socket_origin = f" wss://{authority}" if party is not None and request.path.startswith("/after/") else ""
        response.headers.update({
            "Cache-Control":"no-store", "X-Content-Type-Options":"nosniff",
            "X-Frame-Options":"DENY", "Referrer-Policy":"no-referrer",
            "Content-Security-Policy":f"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'{socket_origin}; manifest-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
            "Permissions-Policy":"camera=(), microphone=(), geolocation=()",
        })
        return response

    @app.get("/")
    def index():
        return send_from_directory(ROOT, "index.html")

    @app.get("/<filename>")
    def asset(filename):
        if filename not in FILES:
            return error("NOT_FOUND",404)
        return send_from_directory(ROOT, filename)

    @app.route("/api/v2/<path:path>",methods=["GET","POST"])
    def proxy(path):
        if API.get(path) != request.method:
            return error("NOT_FOUND",404)
        token = request.headers.get("Authorization","")
        if token and not re.fullmatch(r"Bearer [A-Za-z0-9_-]{1,128}", token):
            return error("INVALID_TOKEN",400)
        if path not in PUBLIC and not token:
            return error("UNAUTHENTICATED",401)
        body = None
        if request.method == "POST":
            if not request.is_json:
                return error("INVALID_REQUEST",400)
            obj = request.get_json(silent=True)
            if not isinstance(obj,dict):
                return error("INVALID_REQUEST",400)
            body = json.dumps(obj,separators=(",",":")).encode()
            if len(body)>8192:
                return error("INVALID_REQUEST",400)
        status, content = forward(path,request.method,body,token)
        # Web uses memory-only sessions; do not deliver permanent device secrets.
        if status == 200 and path == "auth/login":
            obj = json.loads(content)
            obj.pop("device_credential",None)
            content = json.dumps(obj).encode()
        return Response(content,status=status,mimetype="application/json")
    if party is not None:
        from afterhours.api import mount
        mount(app,origin,forward,party,address)
    return app

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host",required=True)
    parser.add_argument("--name",default="adega.home.arpa")
    parser.add_argument("--port",type=int,default=9445)
    parser.add_argument("--cert",type=Path,required=True)
    parser.add_argument("--key",type=Path,required=True)
    args = parser.parse_args()
    address=ipaddress.IPv4Address(args.host)
    if os.geteuid()==0 or not any(address in net for net in PRIVATE):
        parser.error("Use a conta pessoal sem sudo e um IPv4 privado.")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?",args.name) or "." not in args.name or not 1024<=args.port<=65535:
        parser.error("Nome DNS ou porta inválidos.")
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.cert,args.key)
    print(f"ADEGA Remote Web · https://{args.name}:{args.port}/",flush=True)
    party=None
    if os.getenv("ADEGA_AFTER_HOURS")=="1":
        state=Path.home()/".local/state/adega-after-hours"
        state.mkdir(mode=0o700,parents=True,exist_ok=True)
        party=state/"party.sqlite3"
    create_app(args.name,args.port,party=party,address=str(address)).run(host=str(address),port=args.port,
                                       ssl_context=context,debug=False,use_reloader=False,threaded=True)
if __name__=="__main__":
    main()
