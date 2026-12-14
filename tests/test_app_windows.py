import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'deployment/kiosk'))
from app_windows import WindowTracker, parse_windows, close_window

class WindowTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_windows('0x01000001 0 host ADEGA\n0x02000002 0 host Firefox\ninvalid\n0xZZ\n0x0'), {0x01000001,0x02000002})
    def test_baseline_not_closed(self):
        self.assertEqual(WindowTracker({1,2},0).targets({1,2,3}),{3})
    def test_window_when_parent_exits(self):
        self.assertEqual(WindowTracker({1},0).observe({1,2},0,6),'active')
    def test_external_close_returns(self):
        t=WindowTracker({1},0); t.observe({1,2},None,1)
        self.assertEqual(t.observe({1},None,2),'waiting')
        self.assertEqual(t.observe({1},None,2.41),'done')
    def test_startup_running_not_failed(self):
        t=WindowTracker({1},0); t.observe({1},None,1)
        self.assertEqual(t.observe({1},None,100),'waiting')
    def test_failed_launch(self):
        t=WindowTracker({1},0); t.observe({1},1,1)
        self.assertEqual(t.observe({1},1,6),'failed')
    def test_cancel_startup(self):
        t=WindowTracker({1},0); t.closing=True; t.observe({1},None,1)
        self.assertEqual(t.observe({1},None,1.21),'done')
    def test_pending_close_stays_active(self):
        t=WindowTracker({1},0); t.closing=True
        self.assertEqual(t.observe({1,2},0,30),'active')
    def test_transient_window_gap(self):
        t=WindowTracker({1},0); t.observe({1,2},None,1); t.observe({1},None,2)
        self.assertEqual(t.observe({1,3},None,2.1),'active')
    def test_close_settle_not_instant(self):
        t=WindowTracker({1},0); t.closing=True
        self.assertEqual(t.observe({1},None,1),'waiting')
        self.assertEqual(t.observe({1},None,1.1),'waiting')
        self.assertEqual(t.observe({1},None,1.21),'done')
    def test_external_close_settle_not_instant(self):
        t=WindowTracker({1},0); t.observe({1,2},None,1)
        self.assertEqual(t.observe({1},None,2),'waiting')
        self.assertEqual(t.observe({1},None,2.3),'waiting')
        self.assertEqual(t.observe({1},None,2.41),'done')
    def test_close_command(self):
        with patch('app_windows.subprocess.run') as run:
            close_window(42)
            self.assertEqual(run.call_args.args[0],['wmctrl','-ic','0x2a'])
    def test_invalid_window(self):
        with self.assertRaises(ValueError): close_window(0)

if __name__=='__main__': unittest.main()
