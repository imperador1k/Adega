import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

source = Path(__file__).resolve().parents[2] / 'deployment/install_autostart.py'
spec = importlib.util.spec_from_file_location('autostart', source)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class StartupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name)
        units=home/'units'; auto=home/'autostart'; state=home/'state'
        units.mkdir(); auto.mkdir()
        core=units/'adega-core.service'; lan=units/'adega-secure-lan.service'; desktop=auto/'adega-v08.desktop'
        self.legacy=auto/'adega-remote.desktop'
        self.original=b'[Desktop Entry]\nName=Old\nExec=old.sh\n'
        self.legacy.write_bytes(self.original)
        patcher=patch.multiple(m, UNITS=units, AUTO=auto, STATE=state, LEGACY=self.legacy, CORE=core, LAN=lan, DESKTOP=desktop, START=state/'start-session.sh', MANAGED=(core,lan,desktop), TLS=home/'tls')
        patcher.start(); self.addCleanup(patcher.stop)
        p=patch.object(m,'preflight',return_value='192.168.1.88'); p.start(); self.addCleanup(p.stop)
        p=patch.object(m,'ctl',return_value=subprocess.CompletedProcess([],0,'loaded\n','')); self.ctl=p.start(); self.addCleanup(p.stop)

    def test_install_and_rollback(self):
        m.install()
        self.assertIn('Hidden=true',self.legacy.read_text())
        self.assertEqual((m.STATE/'legacy.desktop').read_bytes(),self.original)
        self.assertTrue(all(p.exists() for p in m.MANAGED))
        self.assertIn('--websocket',m.CORE.read_text())
        self.assertIn('--host 192.168.1.88',m.LAN.read_text())
        calls=[c.args for c in self.ctl.call_args_list]
        self.assertLess(calls.index(('stop','adega-remote.service')),calls.index(('start','adega-core.service','adega-secure-lan.service')))
        m.rollback()
        self.assertEqual(self.legacy.read_bytes(),self.original)
        self.assertFalse(any(p.exists() for p in m.MANAGED)); self.assertFalse(m.STATE.exists())

    def test_no_overwrite(self):
        m.CORE.write_text('custom')
        with self.assertRaises(RuntimeError): m.install()
        self.assertEqual(m.CORE.read_text(),'custom'); self.assertEqual(self.legacy.read_bytes(),self.original)

    def test_no_legacy(self):
        self.legacy.unlink(); m.install(); m.rollback(); self.assertFalse(self.legacy.exists())

    def test_no_marker(self):
        with self.assertRaises(RuntimeError): m.rollback()
        self.assertEqual(self.legacy.read_bytes(),self.original)

    def test_missing_unit(self):
        self.ctl.return_value=subprocess.CompletedProcess([],1,'not-found\n','')
        m.stop_if_loaded('missing.service'); self.assertEqual(self.ctl.call_count,1)

    def test_stop_error_not_ignored(self):
        self.ctl.side_effect=[subprocess.CompletedProcess([],0,'loaded\n',''),subprocess.CalledProcessError(1,'stop')]
        with self.assertRaises(subprocess.CalledProcessError): m.stop_if_loaded('legacy.service')

    def test_host(self):
        m.TLS.mkdir(); f=m.TLS/'host.json'; f.write_text(json.dumps({'host':'192.168.1.88'})); self.assertEqual(m.host_value(),'192.168.1.88')
        f.write_text(json.dumps({'host':'8.8.8.8'}))
        with self.assertRaises(ValueError): m.host_value()

    def test_session_shell_syntax(self):
        subprocess.run(['bash','-n'],input=m.render('192.168.1.88')[3],text=True,check=True)

if __name__=='__main__': unittest.main()
