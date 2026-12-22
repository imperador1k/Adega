import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import rotate10 as keys


class Rotation(unittest.TestCase):
    def test_owner(self):
        with tempfile.TemporaryDirectory() as d, patch.object(keys,'OLD',keys.digest(b'fixture')):
            p=Path(d).resolve()
            (p/'lock').touch()
            state=dict(high=1,seen=dict(sequence=1,digest='ca7165f89a4a656e94b977f62dff0acfab0190a7b2952efef95e6b9603eac6a8'))
            (p/'state.json').write_text(json.dumps(state))
            keys.write(p/'release.pem',b'fixture')
            for op,pin in [('check',keys.OLD),('install',keys.NEW),('install',keys.NEW),('rollback',keys.OLD),('install',keys.NEW)]:
                self.assertEqual(keys.rotate(p,op),pin)
            keys.write(p/'release-system9.bak',b'bad')
            with self.assertRaises(ValueError):
                keys.rotate(p,'rollback')
            self.assertEqual(keys.read(p/'release.pem'),keys.PUBLIC)
            state['high']=2
            (p/'state.json').write_text(json.dumps(state))
            with self.assertRaises(ValueError):
                keys.rotate(p,'rollback')
