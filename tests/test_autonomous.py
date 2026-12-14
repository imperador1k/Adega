import importlib.util
import pathlib
import socket
import tempfile
import unittest
from unittest.mock import patch, Mock

spec=importlib.util.spec_from_file_location('autonomous',pathlib.Path(__file__).parents[1]/'deployment/autonomous.py')
a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def interface(name,*ips):
    return {'ifname':name,'addr_info':[{'family':'inet','scope':'global','local':ip} for ip in ips]}

def session(**kwargs):
    return {'Name':'adega-kiosk','Seat':'seat0','Type':'x11','Remote':'no','Active':'yes',**kwargs}

class AddressTests(unittest.TestCase):
    def test_hotspot(self):
        self.assertEqual(a.select_address([{'dev':'wlan0'}],[interface('wlan0','10.70.29.213')]),'10.70.29.213')
    def test_home(self):
        self.assertEqual(a.select_address([{'dev':'wlan0'}],[interface('wlan0','192.168.1.88')]),'192.168.1.88')
    def test_primary_metric(self):
        self.assertEqual(a.select_address([{'dev':'wlan0','metric':600},{'dev':'eth0','metric':100}],[interface('wlan0','10.0.0.2'),interface('eth0','172.16.0.2')]),'172.16.0.2')
    def test_reject_public(self):
        self.assertIsNone(a.select_address([{'dev':'wlan0'}],[interface('wlan0','8.8.8.8')]))
    def test_reject_cgnat(self):
        self.assertIsNone(a.select_address([{'dev':'wlan0'}],[interface('wlan0','100.64.0.2')]))
    def test_reject_loopback(self):
        self.assertIsNone(a.select_address([{'dev':'lo'}],[interface('lo','127.0.0.1')]))
    def test_offline(self):
        self.assertIsNone(a.select_address([],[interface('wlan0','192.168.1.88')]))
    def test_multiple_primary(self):
        self.assertIsNone(a.select_address([{'dev':'wlan0'},{'dev':'eth0'}],[interface('wlan0','192.168.1.88'),interface('eth0','10.0.0.2')]))
    def test_preferred_source(self):
        self.assertEqual(a.select_address([{'dev':'wlan0','prefsrc':'192.168.1.88'}],[interface('wlan0','192.168.1.88','192.168.1.89')]),'192.168.1.88')
    def test_ambiguous_ip(self):
        self.assertIsNone(a.select_address([{'dev':'wlan0'}],[interface('wlan0','192.168.1.88','192.168.1.89')]))
    def test_tentative(self):
        i=interface('wlan0','192.168.1.88'); i['addr_info'][0]['tentative']=True
        self.assertIsNone(a.select_address([{'dev':'wlan0'}],[i]))

class SessionTests(unittest.TestCase):
    def test_active(self):
        self.assertEqual(a.active_kiosk([('4',session())]),'4')
    def test_maintenance(self):
        self.assertIsNone(a.active_kiosk([('4',session(Name='imperador1k'))]))
    def test_inactive(self):
        self.assertIsNone(a.active_kiosk([('4',session(Active='no'))]))
    def test_ssh(self):
        self.assertIsNone(a.active_kiosk([('4',session(Remote='yes',Seat=''))]))
    def test_multiple(self):
        self.assertIsNone(a.active_kiosk([('4',session()),('5',session())]))
    def test_socket_is_not_regular_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'input.sock';p.touch()
            with patch.object(a,'SOCKET',p):
                self.assertIsNone(a.bridge_identity())
    def test_real_socket_with_mock_logind(self):
        with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_UNIX) as s:
            p=pathlib.Path(d)/'input.sock';s.bind(str(p))
            with patch.object(a,'SOCKET',p),patch.object(a.pwd,'getpwnam',return_value=Mock(pw_uid=p.stat().st_uid)),patch.object(a,'kiosk_session',return_value='4'):
                self.assertEqual(a.bridge_identity(),('4',p.stat().st_dev,p.stat().st_ino))
    def test_supervisor_stops_on_network_change(self):
        child=Mock();child.poll.return_value=None;child.__enter__=Mock(return_value=child);child.__exit__=Mock(return_value=False)
        with patch.object(a,'lan_address',side_effect=['10.70.29.213','192.168.1.88']),patch.object(a.subprocess,'Popen',return_value=child) as run,patch.object(a.signal,'signal'):
            self.assertEqual(a.supervise('tls'),0);child.terminate.assert_called_once(); self.assertIn('10.70.29.213',run.call_args.args[0])
    def test_supervisor_stops_on_signout(self):
        child=Mock();child.poll.return_value=None;child.__enter__=Mock(return_value=child);child.__exit__=Mock(return_value=False)
        with patch.object(a,'bridge_identity',side_effect=[('4',1,2),None]),patch.object(a.subprocess,'Popen',return_value=child),patch.object(a.signal,'signal'):
            self.assertEqual(a.supervise('core'),0);child.terminate.assert_called_once()
    def test_supervisor_stops_on_new_socket(self):
        child=Mock();child.poll.return_value=None;child.__enter__=Mock(return_value=child);child.__exit__=Mock(return_value=False)
        with patch.object(a,'bridge_identity',side_effect=[('4',1,2),('4',1,3)]),patch.object(a.subprocess,'Popen',return_value=child),patch.object(a.signal,'signal'):
            self.assertEqual(a.supervise('core'),0);child.terminate.assert_called_once()

if __name__=='__main__': unittest.main()
