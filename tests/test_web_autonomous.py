import tempfile
import unittest
from pathlib import Path
from deployment.web_autonomous import state, command

class WebSupervisor(unittest.TestCase):
    def test_wait_and_reload(self):
        with tempfile.TemporaryDirectory() as root:
            cert=Path(root)/'cert'
            key=Path(root)/'key'
            self.assertIsNone(state('192.168.1.20',cert,key))
            cert.write_text('test certificate')
            key.write_text('test key')
            a=state('192.168.1.20',cert,key)
            self.assertIsNotNone(a)
            self.assertIsNone(state(None,cert,key))
            self.assertNotEqual(a,state('192.168.1.21',cert,key))
            cert.write_text('new test certificate')
            self.assertNotEqual(a,state('192.168.1.20',cert,key))
    def test_command(self):
        cmd=command('192.168.1.20')
        self.assertIn('192.168.1.20',cmd)
        self.assertIn('9445',cmd)
        self.assertIn('adega-connect.duckdns.org',cmd)
        self.assertIn('deployment.web_remote',cmd)
