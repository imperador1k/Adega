#!/usr/bin/env python3
"""Advertise a ready ADEGA kiosk via Avahi. No tokens or private keys advertised."""
import os
import http.client
import json
import signal
import socket
import ssl
import subprocess
import time
from pathlib import Path
from autonomous import lan_address, bridge_identity

SERVICE = '_adega._tcp'
NAME = 'ADEGA'
HOST = 'adega.home.arpa'
PORT = 9443
CA = Path.home() / '.adega-identity-tls/ca.pem'


def health_matches(data):
    return isinstance(data, dict) and data.get('status') == 'ok' and data.get('target') == 'adega-kiosk' and data.get('bridge') is True


def probe(address, ca, legacy=False):
    context = ssl.create_default_context(cafile=str(ca))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.hostname_checks_common_name = False
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    if legacy:
        # Only the existing local leaf may use the pre-3.13 verification profile.
        # CA, validity, SAN and serverAuth remain mandatory, before any HTTP.
        expected = ssl.PEM_cert_to_DER_cert(Path(ca).with_name('server.pem').read_text('ascii'))
        context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    with socket.create_connection((address, PORT), timeout=2) as raw:
        with context.wrap_socket(raw, server_hostname=HOST) as conn:
            if legacy and conn.getpeercert(binary_form=True) != expected:
                return 'leaf-mismatch'
            conn.sendall(b'GET /api/v2/kiosk/health HTTP/1.1\r\nHost: adega.home.arpa:9443\r\nConnection: close\r\n\r\n')
            with http.client.HTTPResponse(conn) as response:
                response.begin()
                if response.status != 200:
                    return 'http-' + str(response.status)
                data = response.read(4097)
                if len(data) > 4096 or not health_matches(json.loads(data)):
                    return 'invalid-health'
                return 'ready-pinned' if legacy else 'ready'


def diagnosis(address, ca=CA):
    try:
        try:
            return probe(address, ca)
        except ssl.SSLCertVerificationError as error:
            if error.verify_code != 85:  # X509_V_ERR_MISSING_AUTHORITY_KEY_IDENTIFIER
                raise
            return probe(address, ca, legacy=True)
    except ssl.SSLCertVerificationError as error:
        return 'certificate-' + str(error.verify_code)
    except ssl.SSLError:
        return 'tls-error'
    except (OSError, ValueError, http.client.HTTPException):
        return 'transport-or-payload'


def verified_ready(address, ca=CA):
    return diagnosis(address, ca) in ('ready', 'ready-pinned')


def report(address, stage, advertising):
    # Optional public telemetry. No identity data, keys, tokens or exception text.
    root = Path('/run/adega-connect')
    try:
        tmp = root / 'status.tmp'
        tmp.write_text(json.dumps(dict(ip=address, stage=stage, advertising=advertising)))
        tmp.chmod(0o644)
        tmp.replace(root / 'status.json')
    except OSError:
        pass


def publish_command(address):
    return ['/usr/bin/avahi-publish-service', NAME, SERVICE, str(PORT), 'protocol=1', 'ipv4=' + address]


def ready_address():
    address = lan_address()
    return address if address and bridge_identity() and verified_ready(address) else None


def stop_child(child):
    if child is None or child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=3)


def main():
    running = True
    def stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    child, published = None, None
    previous = None
    try:
        while running:
            address = lan_address()
            stage = 'no-address' if not address else 'no-bridge' if not bridge_identity() else diagnosis(address)
            current = address if stage in ('ready', 'ready-pinned') else None
            if child is not None and child.poll() is not None:
                stage = 'avahi-exited'
            if stage != previous:
                print('ADEGA Connect:', stage, flush=True)
                previous = stage
            if current != published or (child is not None and child.poll() is not None):
                stop_child(child)
                child, published = None, None
                if current and running:
                    child = subprocess.Popen(publish_command(current))
                    published = current
                    print('Advertising ADEGA', flush=True)
                else:
                    print('ADEGA not ready; advertisement withdrawn', flush=True)
            report(address, stage, bool(child and child.poll() is None))
            time.sleep(3)
    finally:
        stop_child(child)

if __name__ == '__main__':
    main()
