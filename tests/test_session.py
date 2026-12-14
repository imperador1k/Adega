import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'deployment/kiosk'))
from session import supervise

class Fake:
    def __init__(self, code): self.returncode=code
    def poll(self): return self.returncode
    def __enter__(self): return self
    def __exit__(self, *args): pass

class Tests(unittest.TestCase):
    def run_codes(self, codes):
        seq=iter(codes)
        return supervise(Fake(None), lambda:Fake(next(seq)), sleep=lambda n:None, clock=lambda:0)
    def test_maintenance(self): self.assertEqual(self.run_codes([42]),0)
    def test_closed_restarts(self): self.assertEqual(self.run_codes([0,42]),0)
    def test_crashed_restarts(self): self.assertEqual(self.run_codes([1,42]),0)
    def test_failure_limit(self): self.assertEqual(self.run_codes([1]*5),1)
    def test_wm_dead(self): self.assertEqual(supervise(Fake(1),lambda:self.fail('launched')),1)
    def test_launcher_syntax(self):
        p=Path(__file__).resolve().parents[1]/'deployment/kiosk/launcher.py'
        compile(p.read_text(),str(p),'exec')

if __name__=='__main__': unittest.main()
