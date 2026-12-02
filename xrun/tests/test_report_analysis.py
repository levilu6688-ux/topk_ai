import os
import sys
import tempfile
import threading
import unittest


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from ReportAnalysis import ReportAnalysis


class ReportAnalysisVerdictTest(unittest.TestCase):
    def analyze(self, body):
        with tempfile.TemporaryDirectory() as sim_dir:
            with open(os.path.join(sim_dir, 'simv.log'), 'w') as fpt:
                fpt.write('+ntb_random_seed=123\n')
                fpt.write('\n'.join(body) + '\n')
                fpt.write('V C S   S i m u l a t i o n   R e p o r t\n')
                fpt.write('Time: 100 ps\n')
                fpt.write('CPU Time: 0.1 seconds;\n')
                fpt.write('normal end\n')

            analysis = object.__new__(ReportAnalysis)
            analysis.lock = threading.Lock()
            analysis.rslts_list = []
            analysis.current_time = 'unit_test'
            analysis.LogAna({
                'sim_dir': sim_dir,
                'dummy_log': [],
                'data_base': 'unit_test',
            })
            return analysis.rslts_list[0]

    def test_expected_uvm_error_before_pass_is_pass(self):
        result = self.analyze([
            'UVM_ERROR expected protocol violation was caught',
            'TEST CASE PASSED',
        ])
        self.assertEqual(result['status'], 'PASS')

    def test_last_testcase_verdict_wins(self):
        result = self.analyze([
            'TEST CASE FAILED',
            'TEST CASE PASSED',
        ])
        self.assertEqual(result['status'], 'PASS')

    def test_uvm_error_without_verdict_is_fail(self):
        result = self.analyze(['UVM_ERROR unexpected protocol violation'])
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('UVM_ERROR unexpected', result['errlog'])


if __name__ == '__main__':
    unittest.main()
