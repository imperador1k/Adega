import http.server
import json
from pathlib import Path
import ssl
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deployment'))
import discovery
import identity_tls

class DiscoveryTests(unittest.TestCase):
    def test_health(self):
        self.assertTrue(discovery.health_matches({'status':'ok','target':'adega-kiosk','bridge':True}))
        for value in (None, [], {}, {'status':'ok','target':'adega-kiosk','bridge':False}, {'status':'ok','target':'xfce','bridge':True}, {'status':'ok','target':'adega-kiosk','bridge':1}):
            self.assertFalse(discovery.health_matches(value))
    def test_command(self):
        self.assertEqual(discovery.publish_command('10.70.29.213'), ['/usr/bin/avahi-publish-service','ADEGA','_adega._tcp','9443','protocol=1','ipv4=10.70.29.213'])
    def test_no_session(self):
        with patch.object(discovery,'lan_address',return_value='10.1.2.3'), patch.object(discovery,'bridge_identity',return_value=None), patch.object(discovery,'verified_ready') as verify:
            self.assertIsNone(discovery.ready_address()); verify.assert_not_called()
    def test_no_network(self):
        with patch.object(discovery,'lan_address',return_value=None), patch.object(discovery,'bridge_identity') as bridge:
            self.assertIsNone(discovery.ready_address()); bridge.assert_not_called()
    def test_ready(self):
        with patch.object(discovery,'lan_address',return_value='10.1.2.3'), patch.object(discovery,'bridge_identity',return_value=('60',28,5589)), patch.object(discovery,'verified_ready',return_value=True):
            self.assertEqual(discovery.ready_address(),'10.1.2.3')
    def test_unready(self):
        with patch.object(discovery,'lan_address',return_value='10.1.2.3'), patch.object(discovery,'bridge_identity',return_value=('60',28,5589)), patch.object(discovery,'verified_ready',return_value=False):
            self.assertIsNone(discovery.ready_address())

class RealTlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.cert=Path(cls.tmp.name)/'cert'
        identity_tls.init(cls.cert)
        cls.other=Path(cls.tmp.name)/'other'
        identity_tls.init(cls.other)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def probe(self, data, status=200, ca=None, name=discovery.HOST):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(status); self.end_headers(); self.wfile.write(json.dumps(data).encode())
            def log_message(self,*args): pass
        with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
            server.socket=identity_tls.tls_context(self.cert).wrap_socket(server.socket,server_side=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            try:
                with patch.object(discovery,'PORT',server.server_port), patch.object(discovery,'HOST',name):
                    return discovery.verified_ready('127.0.0.1',ca or self.cert/'ca.pem')
            finally: server.shutdown(); thread.join()
    def test_valid(self): self.assertTrue(self.probe({'status':'ok','target':'adega-kiosk','bridge':True}))
    def test_wrong_ca(self): self.assertFalse(self.probe({'status':'ok','target':'adega-kiosk','bridge':True},ca=self.other/'ca.pem'))
    def test_wrong_name(self): self.assertFalse(self.probe({'status':'ok','target':'adega-kiosk','bridge':True},name='other.home.arpa'))
    def test_wrong_target(self): self.assertFalse(self.probe({'status':'ok','target':'xfce','bridge':True}))
    def test_http_failure(self): self.assertFalse(self.probe({'status':'ok','target':'adega-kiosk','bridge':True},503))


class LegacyLeafTests(RealTlsTests):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Explicitly omit AKI to reproduce OpenSSL error 85 on modern Python.
        import subprocess
        base = cls.cert
        ext = base/'ext'
        ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:adega.home.arpa\nauthorityKeyIdentifier=none\n')
        def run(*args):
            subprocess.run(['openssl', *args], cwd=base, check=True, capture_output=True)
        run('req','-x509','-newkey','rsa:2048','-nodes','-subj','/CN=Test CA',
            '-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign',
            '-keyout','ca.key','-out','ca.pem')
        run('req','-new','-key','server.key','-subj','/CN=Test','-out','req')
        run('x509','-req','-in','req','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial',
            '-extfile','ext','-out','server.pem')

    def test_strict_error_and_leaf_pin(self):
        data = {'status':'ok','target':'adega-kiosk','bridge':True}
        with patch.object(discovery, 'probe', wraps=discovery.probe) as observed:
            self.assertTrue(self.probe(data))
            self.assertEqual(observed.call_count, 2)
        with patch.object(ssl,'PEM_cert_to_DER_cert',return_value=b'wrong'):
            self.assertFalse(self.probe(data))
if __name__=='__main__': unittest.main()
