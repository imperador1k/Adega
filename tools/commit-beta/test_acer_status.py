import unittest
from unittest.mock import patch, call
import acer_status as agent


class Setup(unittest.TestCase):
    def test_prepare_once(self):
        old = dict(channel='beta', mode='check', high=1, status='CURRENT')
        auto = dict(old, mode='auto')
        ready = dict(auto, status='STAGED')
        with patch.object(agent, 'read', side_effect=[old, auto, ready, ready]), \
                patch.object(agent, 'request') as send:
            self.assertEqual(agent.configure(), ready)
            self.assertEqual(agent.configure(), ready)
            self.assertEqual(send.call_args_list, [call('auto'), call('fetch')])

    def test_protected(self):
        for change in [dict(channel='stable'), dict(status='DEFER'), dict(pending={}), dict(status='HELD')]:
            state = dict(channel='beta', status='CURRENT') | change
            with patch.object(agent, 'read', return_value=state), patch.object(agent, 'request') as send:
                self.assertRaises(SystemExit, agent.configure)
                send.assert_not_called()


if __name__ == '__main__':
    unittest.main()
