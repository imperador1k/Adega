#!/usr/bin/env python3
"""Advertise a ready ADEGA kiosk via Avahi. No tokens or private keys advertised."""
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


def verified_ready(address, ca=CA):
    """Use the real TLS name and CA even for the local readiness probe."""
    try:
        context = ssl.create_default_context(cafile=str(ca))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        with socket.create_connection((address, PORT), timeout=2) as raw:
            with context.wrap_socket(raw, server_hostname=HOST) as conn:
                conn.sendall(b'GET /api/v2/kiosk/health HTTP/1.1\r\nHost: adega.home.arpa:9443\r\nConnection: close\r\n\r\n')
                with http.client.HTTPResponse(conn) as response:
                    response.begin()
                    if response.status != 200:
                        return False
                    data = response.read(4097)
                    return len(data) <= 4096 and health_matches(json.loads(data))
    except (OSError, ValueError, http.client.HTTPException):
        return False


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
    try:
        while running:
            current = ready_address()
            if current != published or (child is not None and child.poll() is not None):
                stop_child(child)
                child, published = None, None
                if current and running:
                    child = subprocess.Popen(publish_command(current))
                    published = current
                    print('Advertising ADEGA on', current, flush=True)
                else:
                    print('ADEGA not ready; advertisement withdrawn', flush=True)
            time.sleep(3)
    finally:
        stop_child(child)

if __name__ == '__main__':
    main()
