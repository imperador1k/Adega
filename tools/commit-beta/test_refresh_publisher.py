import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import types
import json
import refresh_publisher as r


class Publisher(unittest.TestCase):
    def test_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d)/'ADEGA-Beta'
            (h/'update').mkdir(parents=True)
            (h/'enabled').touch()
            (h/'config.json').write_text(json.dumps(dict(root=d, state=str(h), manager='old')))
            for f in ('Sign.ps1','update/bundle.py','update/__init__.py','beta.py'):
                (h/f).write_bytes(b'# old')
            def fake(repo, *args):
                if args[0] == 'branch':
                    return b'beta/sofa'
                if args[-1] == 'hooks/post-commit':
                    file = h/repo.name
                    file.write_text('# ADEGA-Beta-v1 '+(h/'beta.py').as_posix()+' enqueue '+repo.name)
                    return str(file).encode()
                if args[-1] == r.REV+':tools/commit-beta/beta.py':
                    return b'# afterhours/static/ web_remote/'
                return b'# old'
            with patch.object(r,'git',fake), patch.dict(os.environ,LOCALAPPDATA=d), \
                 patch.dict(r.sys.modules,msvcrt=types.SimpleNamespace(locking=lambda *a:None,LK_NBLCK=1)), \
                 patch.object(r.sys,'argv',['test','--apply']):
                r.main()
                self.assertIn(b'web_remote/',(h/'beta.py').read_bytes())
                self.assertEqual(next(h.glob('*.bak')).read_bytes(),b'# old')
                r.main()
                (h/'beta.py').write_bytes(b'# custom')
                with self.assertRaises(SystemExit):
                    r.main()
                self.assertEqual((h/'beta.py').read_bytes(),b'# custom')
