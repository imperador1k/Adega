import unittest
from unittest.mock import patch
import activate_rc10 as a


class Activation(unittest.TestCase):
    def setUp(self):
        self.state = dict(channel='beta', high=1, status='STAGED', offered=a.VERSION,
                          active='old', slots={'old': {'versions': {'os':'1.0-rc9.1'}}},
                          candidate=a.DIGEST, seen=dict(sequence=2, digest=a.DIGEST))

    def test_exact(self):
        a.eligible(self.state)

    def test_refuse_drift(self):
        for change in (dict(channel='stable'), dict(high=2), dict(pending={}),
                       dict(status='BUSY'), dict(offered='other'), dict(defer=10**11),
                       dict(candidate='0'*64), dict(seen=dict(sequence=3, digest=a.DIGEST))):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                a.eligible(self.state | change)

    def test_peer(self):
        with patch.object(a.socket, 'socket') as sock:
            c = sock.return_value.__enter__.return_value
            c.getsockopt.return_value = a.struct.pack('3i', 1, a.os.getuid()+1, 0)
            with self.assertRaises(SystemExit):
                a.submit()
            c.sendall.assert_not_called()
