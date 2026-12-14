import sys
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployment/kiosk'))
import protect_session as p
from session import configure_shortcuts

class Tests(unittest.TestCase):
    def test_shortcuts_only_safe(self):
        run=Mock(return_value=Mock(stdout='/xfwm4/custom/override\n/commands/custom/override\n'))
        configure_shortcuts(run)
        args=[c.args[0] for c in run.call_args_list]
        self.assertIn(['/usr/bin/xfconf-query','-c','xfce4-keyboard-shortcuts','-p','/xfwm4/custom','-r','-R'],args)
        self.assertEqual(len([x for x in args if 'close_window_key' in x]),1)
        self.assertFalse(any('show_desktop_key' in x or 'cycle_windows_key' in x for x in args))
    def test_no_reset_when_custom_absent(self):
        run=Mock(return_value=Mock(stdout=''))
        configure_shortcuts(run)
        self.assertFalse(any('-R' in c.args[0] for c in run.call_args_list))
    def test_verifies_owner_and_kiosk(self):
        with patch.object(p,'accessible',side_effect=lambda user,path: user==p.OWNER or path==p.RESTRICTED):
            p.verify([p.FIREFOX,p.CHROME])
    def test_refuses_kiosk_traversal(self):
        with patch.object(p,'accessible',return_value=True):
            with self.assertRaises(RuntimeError): p.verify([p.CHROME])
    def test_refuses_owner_lockout(self):
        with patch.object(p,'accessible',return_value=False):
            with self.assertRaises(RuntimeError): p.verify([p.CHROME])
    def test_refuses_restricted_browser_lockout(self):
        with patch.object(p,'accessible',side_effect=lambda user,path:user==p.OWNER):
            with self.assertRaises(RuntimeError): p.verify([p.CHROME])
    def test_directory_checks(self):
        import tempfile,os
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(p.checked_dir(Path(d),os.getuid()),Path(d))
            q=Path(d)/'link';q.symlink_to(d)
            with self.assertRaises(RuntimeError): p.checked_dir(q,os.getuid())

if __name__=='__main__': unittest.main()
