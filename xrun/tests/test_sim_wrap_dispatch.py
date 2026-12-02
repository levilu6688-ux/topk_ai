import os
import sys
import unittest
from types import SimpleNamespace


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from SimWrap import SimWrap


class SimWrapDispatchTest(unittest.TestCase):
    def make_wrap(self, commands, max_parallel):
        wrap = object.__new__(SimWrap)
        wrap.cmd_args = SimpleNamespace(max_parallel=max_parallel)
        wrap.GenCmd = lambda: commands
        wrap.BeautifulPrint = lambda *args, **kwargs: None
        wrap.log = SimpleNamespace(info=lambda *args, **kwargs: None)
        return wrap

    def test_single_case_runs_directly(self):
        wrap = self.make_wrap(['single'], max_parallel=8)
        direct_calls = []
        lsf_calls = []
        wrap.run_command_popen = lambda cmd: direct_calls.append(cmd) or True
        wrap.LsfMap = lambda *args, **kwargs: lsf_calls.append((args, kwargs))

        self.assertTrue(wrap.CmdRun())
        self.assertEqual(direct_calls, ['single'])
        self.assertEqual(lsf_calls, [])

    def test_multiple_cases_with_parallel_one_use_lsf_monitor(self):
        wrap = self.make_wrap(['case_a', 'case_b'], max_parallel=1)
        direct_calls = []
        lsf_calls = []
        wrap.run_command_popen = lambda cmd: direct_calls.append(cmd) or True
        wrap.LsfMap = lambda *args, **kwargs: lsf_calls.append((args, kwargs))

        self.assertTrue(wrap.CmdRun())
        self.assertEqual(direct_calls, [])
        self.assertEqual(lsf_calls, [((['case_a', 'case_b'],), {'scan_time': 0.5})])

    def test_multiple_cases_with_parallel_many_use_lsf_monitor(self):
        wrap = self.make_wrap(['case_a', 'case_b'], max_parallel=8)
        direct_calls = []
        lsf_calls = []
        wrap.run_command_popen = lambda cmd: direct_calls.append(cmd) or True
        wrap.LsfMap = lambda *args, **kwargs: lsf_calls.append((args, kwargs))

        self.assertTrue(wrap.CmdRun())
        self.assertEqual(direct_calls, [])
        self.assertEqual(lsf_calls, [((['case_a', 'case_b'],), {'scan_time': 0.5})])


if __name__ == '__main__':
    unittest.main()
