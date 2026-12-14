"""Mocked subprocess boundary: never touches a real desktop."""
import subprocess
import unittest
from unittest.mock import Mock
from backend.core_v2.linux_adapter import LinuxAdapter
from backend.core_v2.identity import ApiError

class LinuxAdapterTests(unittest.TestCase):
    def setUp(self):
        self.run=Mock(return_value=subprocess.CompletedProcess([],0,stdout=''))
        self.spawn=Mock()
        self.a=LinuxAdapter(self.run,self.spawn)
    def args(self):
        self.assertFalse(self.run.call_args.kwargs['shell'])
        self.assertEqual(self.run.call_args.kwargs['timeout'],1.5)
        return self.run.call_args.args[0]
    def test_move(self):
        self.assertEqual(self.a.dispatch('pointer.move',{'dx':-12,'dy':3}),'dispatched')
        self.assertEqual(self.args(),['xdotool','mousemove_relative','--','-12','3'])
    def test_click(self):
        self.a.dispatch('pointer.click',{'button':'right','count':2}); self.assertEqual(self.args(),['xdotool','click','--repeat','2','--delay','80','3'])
    def test_scroll(self):
        self.a.dispatch('pointer.scroll',{'steps':-4}); self.assertEqual(self.args()[-1],'5')
    def test_key(self):
        self.a.dispatch('keyboard.key',{'key':'Return'}); self.assertEqual(self.args(),['xdotool','key','Return'])
    def test_text_literal(self):
        text='--help; exec hello'; self.a.dispatch('keyboard.text',{'text':text}); self.assertEqual(self.args()[-2:],['--',text])
    def test_volume_cap(self):
        self.run.return_value.stdout='Volume: front-left: 64000 / 98% / -0.5 dB, front-right: 62000 / 95% / -1 dB'
        self.a.dispatch('audio.volume',{'delta':10}); self.assertEqual(self.args()[-1],'100%')
    def test_volume_floor(self):
        self.run.return_value.stdout='Volume: 2%'; self.a.dispatch('audio.volume',{'delta':-10}); self.assertEqual(self.args()[-1],'0%')
    def test_volume_parse_failure(self):
        with self.assertRaises(ApiError): self.a.dispatch('audio.volume',{'delta':5})
        self.assertEqual(self.run.call_count,1)
    def test_mute(self):
        self.a.dispatch('audio.mute',{}); self.assertEqual(self.args(),['pactl','set-sink-mute','@DEFAULT_SINK@','toggle'])
    def test_launch(self):
        self.assertEqual(self.a.dispatch('app.launch',{'id':'spotify'}),'launched'); self.assertEqual(self.spawn.call_args.args[0],['flatpak','run','com.spotify.Client']); self.assertFalse(self.spawn.call_args.kwargs['shell'])
    def test_home(self):
        self.run.return_value.stdout='123\n456\n'; self.a.dispatch('app.home',{}); self.assertEqual(self.args(),['xdotool','windowactivate','456'])
    def test_media(self):
        self.a.dispatch('media.transport',{'operation':'next'}); self.assertEqual(self.args(),['xdotool','key','XF86AudioNext'])
    def test_unauthorised_actions(self):
        for action,args in [('system.shutdown',{}),('app.launch',{'id':'sh'}),('pointer.down',{})]:
            with self.assertRaises(ApiError): self.a.dispatch(action,args)
        self.run.assert_not_called(); self.spawn.assert_not_called()
    def test_timeout_redacted(self):
        self.run.side_effect=subprocess.TimeoutExpired(['xdotool','private text'],1.5)
        with self.assertRaises(ApiError) as err: self.a.dispatch('keyboard.text',{'text':'private text'})
        self.assertEqual(err.exception.code,'ADAPTER_UNAVAILABLE'); self.assertNotIn('private text',str(err.exception))
    def test_failed_process(self):
        self.run.return_value.returncode=1
        with self.assertRaises(ApiError) as err: self.a.dispatch('pointer.move',{'dx':1,'dy':1})
        self.assertEqual(err.exception.code,'ACTION_FAILED')
