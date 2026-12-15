import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from backend.core_v2.identity import ApiError
from backend.core_v2.kiosk_bridge import KioskAdapter,KioskAgent,send,receive
from deployment.kiosk.kiosk_remote import make_dispatch

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'input.sock'
        self.dispatch=Mock(side_effect=lambda a,b: 'launched' if a=='app.launch' else 'dispatched')
        self.agent=KioskAgent(self.dispatch,self.path,os.getuid()).start()
        self.addCleanup(self.agent.close)
        self.adapter=KioskAdapter(self.path,os.getuid())
    def test_preflight(self):
        self.adapter.preflight(); self.dispatch.assert_not_called()
    def test_move(self):
        self.assertEqual(self.adapter.dispatch('pointer.move',{'dx':5,'dy':-2}),'dispatched')
        self.dispatch.assert_called_once_with('pointer.move',{'dx':5,'dy':-2})
    def test_keyboard_literal(self):
        self.adapter.dispatch('keyboard.text',{'text':'Olá; --help'})
        self.dispatch.assert_called_once_with('keyboard.text',{'text':'Olá; --help'})
    def test_launch(self):
        self.assertEqual(self.adapter.dispatch('app.launch',{'id':'youtube'}),'launched')
    def test_invalid(self):
        with self.assertRaises(ApiError): self.adapter.dispatch('app.launch',{'id':'terminal'})
        self.dispatch.assert_not_called()
    def test_server_validates(self):
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(self.path)); send(s,{'action':'pointer.move','args':{'dx':999,'dy':1}})
            self.assertEqual(receive(s),{'status':'error'})
        self.dispatch.assert_not_called()
    def test_wrong_server_uid(self):
        with self.assertRaises(ApiError): KioskAdapter(self.path,os.getuid()+1).preflight()
    def test_disconnect(self):
        self.agent.close()
        with self.assertRaises(ApiError): self.adapter.dispatch('app.home',{})
        self.dispatch.assert_not_called()
    def test_wrong_client_uid(self):
        self.agent.close()
        agent=KioskAgent(self.dispatch,self.path,os.getuid()+1).start()
        self.addCleanup(agent.close)
        with self.assertRaises(ApiError): self.adapter.dispatch('app.home',{})
        self.dispatch.assert_not_called()
    def test_dispatch_error(self):
        self.dispatch.side_effect=ApiError(503,'ACTION_FAILED')
        with self.assertRaises(ApiError): self.adapter.dispatch('app.home',{})
    def test_launch_error_allowlist(self):
        for code, expected, status in [('APP_STARTING','APP_STARTING',409),
                                       ('APPLICATION_UNAVAILABLE','APPLICATION_UNAVAILABLE',503),
                                       ('UNKNOWN','ACTION_FAILED',503)]:
            self.dispatch.side_effect = ApiError(503,code)
            with self.assertRaises(ApiError) as caught:
                self.adapter.dispatch('app.launch',{'id':'lutris'})
            self.assertEqual((caught.exception.code,caught.exception.status),(expected,status))

    def test_socket_mode(self):
        self.assertEqual(self.path.stat().st_mode & 0o777,0o660)
    def test_second_listener_refused(self):
        with self.assertRaises(RuntimeError): KioskAgent(self.dispatch,self.path,os.getuid()).start()
        self.adapter.preflight()

class LauncherDispatchTests(unittest.TestCase):
    def setUp(self):
        self.window=Mock(); self.window.active_app=None; self.window.maintenance_requested=False
        self.window.launch.side_effect=lambda *a:setattr(self.window,'active_app',('youtube',None,None))
        self.local=Mock(); self.local.dispatch.return_value='dispatched'
        self.apps={'youtube':('YouTube', 'x', ['/opt/restricted/firefox','--kiosk'])}
        self.dispatch=make_dispatch(self.window,self.apps,lambda callback:callback(),self.local)
    def test_launch_uses_launcher(self):
        self.assertEqual(self.dispatch('app.launch',{'id':'youtube'}),'launched')
        self.window.launch.assert_called_once_with(None,'YouTube',['/opt/restricted/firefox','--kiosk'])
        self.local.dispatch.assert_not_called()
    def test_home_uses_launcher(self):
        self.window.active_app=object(); self.dispatch('app.home',{})
        self.window.return_to_adega.assert_called_once(); self.local.dispatch.assert_not_called()
    def test_second_app_rejected(self):
        self.window.active_app=object()
        with self.assertRaises(ApiError): self.dispatch('app.launch',{'id':'youtube'})
        self.window.launch.assert_not_called()
    def test_maintenance(self):
        self.window.maintenance_requested=True
        with self.assertRaises(ApiError): self.dispatch('app.launch',{'id':'youtube'})
        self.window.launch.assert_not_called()
    def test_pointer(self):
        self.dispatch('pointer.click',{'button':'left','count':1})
        self.local.dispatch.assert_called_once_with('pointer.click',{'button':'left','count':1})

if __name__=='__main__': unittest.main()
