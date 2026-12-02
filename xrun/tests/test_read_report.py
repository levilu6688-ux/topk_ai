import os
import sys
import unittest


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from ReadReport import ReadReport


class ReadReportLogPathTest(unittest.TestCase):
    def test_all_pass_report_contains_simv_log_path(self):
        report = object.__new__(ReadReport)
        report.version_info = {}
        output = []
        report.ColourPrint = lambda lines, *args: output.extend(lines)

        report.PrintReport('common_special_unpack', {
            'PASS': [{
                'name': 'test_unpack_smoke',
                'status': 'PASS',
                'simseed': '123',
                'simtime': '7500 ps',
                'cputime': '0.5 s',
                'logdir': '/output/unpack/sim/test_unpack_smoke/simv.log',
            }],
            'FAIL': [],
        }, 1, 1)

        self.assertIn('DataBase: common_special_unpack      Simv Log:', output)
        self.assertIn('/output/unpack/sim/test_unpack_smoke/simv.log', output)
        self.assertNotIn(
            'test_unpack_smoke: /output/unpack/sim/test_unpack_smoke/simv.log',
            output,
        )

    def test_all_cases_passed_requires_nonempty_results_without_failures(self):
        report = object.__new__(ReadReport)
        report.result = {
            'common_special_unpack_cov': {
                'PASS': [{'name': 'test_unpack_smoke'}],
                'FAIL': [],
            },
        }

        self.assertTrue(report.AllCasesPassed())

    def test_all_cases_passed_rejects_any_failed_case(self):
        report = object.__new__(ReadReport)
        report.result = {
            'common_special_unpack_cov': {
                'PASS': [{'name': 'test_unpack_smoke'}],
                'FAIL': [{'name': 'test_unpack_reset'}],
            },
        }

        self.assertFalse(report.AllCasesPassed())

    def test_all_cases_passed_rejects_empty_results(self):
        report = object.__new__(ReadReport)
        report.result = {}

        self.assertFalse(report.AllCasesPassed())


if __name__ == '__main__':
    unittest.main()
