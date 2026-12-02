import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from Coverage import Coverage


class CoverageMergeTest(unittest.TestCase):
    def make_coverage(self, all_cases_passed, output_dir):
        coverage = object.__new__(Coverage)
        coverage.stop_flow = all_cases_passed
        coverage.cov_dir = ''
        coverage.cmd_args = SimpleNamespace(
            coverage='common_special_unpack_cov',
            coverage_post_log_root=None,
            coverage_post_script=None,
            lsf_queue=None,
            no_cov_merge=False,
        )
        coverage.GetEnv = lambda name: output_dir
        coverage.BeautifulPrint = lambda *args, **kwargs: None
        coverage.log = SimpleNamespace(
            info=lambda *args, **kwargs: None,
            error=lambda *args, **kwargs: None,
        )
        coverage.MakefileGen = lambda cmd: None
        return coverage

    def test_all_pass_runs_merge_with_expanded_working_directory(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            expected_cov_dir = os.path.join(
                output_dir,
                'coverage',
                'common_special_unpack_cov',
            ).replace('\\', '/')

            with mock.patch('Coverage.os.system', return_value=0) as system:
                coverage()

            merge_cmd = system.call_args_list[-1].args[0]
            self.assertIn(f'-cwd {expected_cov_dir}', merge_cmd.replace('\\', '/'))
            self.assertNotIn('{self.cov_dir}', merge_cmd)

    def test_failed_case_does_not_run_merge(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(False, output_dir)

            with mock.patch('Coverage.os.system', return_value=0) as system:
                coverage()

            system.assert_not_called()

    def test_successful_merge_runs_post_script_with_write(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            script = os.path.join(output_dir, 'backannotate.py')
            with open(script, 'w', encoding='utf-8') as handle:
                handle.write('# test fixture\n')
            coverage.cmd_args.coverage_post_script = script
            coverage.WaitForUrgReport = mock.Mock()

            with mock.patch('Coverage.os.system', return_value=0), mock.patch(
                'Coverage.subprocess.run',
                return_value=SimpleNamespace(returncode=0),
            ) as run:
                coverage()

            run.assert_called_once_with(
                [
                    sys.executable,
                    os.path.abspath(script),
                    '--coverage-dir',
                    coverage.cov_dir,
                    '--write',
                ],
                check=False,
            )
            coverage.WaitForUrgReport.assert_called_once_with()

    def test_post_script_receives_explicit_log_root(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            script = os.path.join(output_dir, 'backannotate.py')
            log_root = os.path.join(output_dir, 'common_special_unpack', 'sim')
            with open(script, 'w', encoding='utf-8') as handle:
                handle.write('# test fixture\n')
            coverage.cmd_args.coverage_post_script = script
            coverage.cmd_args.coverage_post_log_root = log_root
            coverage.WaitForUrgReport = mock.Mock()

            with mock.patch('Coverage.os.system', return_value=0), mock.patch(
                'Coverage.subprocess.run',
                return_value=SimpleNamespace(returncode=0),
            ) as run:
                coverage()

            command = run.call_args.args[0]
            self.assertEqual(command[-2:], ['--log-root', os.path.abspath(log_root)])

    def test_wait_for_urg_report_requires_linked_groups_and_stability(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cov_dir = os.path.join(output_dir, 'coverage')
            report_dir = os.path.join(coverage.cov_dir, 'urgReport')
            os.makedirs(report_dir)
            for name, content in {
                'dashboard.html': '<html>dashboard</html>',
                'groups.html': '<a href="grp0.html">group</a>',
                'asserts.html': '<html>asserts</html>',
                'grp0.html': '<html>coverage group</html>',
            }.items():
                with open(os.path.join(report_dir, name), 'w', encoding='utf-8') as handle:
                    handle.write(content)

            with mock.patch('Coverage.time.sleep'):
                coverage.WaitForUrgReport(timeout=1, interval=0)

    def test_wait_for_urg_report_times_out_when_report_is_missing(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cov_dir = os.path.join(output_dir, 'coverage')

            with self.assertRaisesRegex(SystemExit, '2'):
                coverage.WaitForUrgReport(timeout=0, interval=0)

    def test_wait_for_urg_report_rejects_incomplete_groups_index(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cov_dir = os.path.join(output_dir, 'coverage')
            report_dir = os.path.join(coverage.cov_dir, 'urgReport')
            os.makedirs(report_dir)
            for name in ('dashboard.html', 'groups.html', 'asserts.html'):
                with open(os.path.join(report_dir, name), 'w', encoding='utf-8') as handle:
                    handle.write('<html>incomplete</html>')

            with self.assertRaisesRegex(SystemExit, '2'):
                coverage.WaitForUrgReport(timeout=0, interval=0)

    def test_failed_merge_skips_post_script_and_fails_flow(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cmd_args.coverage_post_script = os.path.join(output_dir, 'unused.py')

            with mock.patch('Coverage.os.system', return_value=1), mock.patch(
                'Coverage.subprocess.run'
            ) as run, self.assertRaisesRegex(SystemExit, '2'):
                coverage()

            run.assert_not_called()

    def test_post_script_is_incompatible_with_no_cov_merge(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cmd_args.no_cov_merge = True
            coverage.cmd_args.coverage_post_script = os.path.join(output_dir, 'unused.py')

            with mock.patch('Coverage.os.system') as system, self.assertRaisesRegex(
                SystemExit, '2'
            ):
                coverage()

            system.assert_not_called()

    def test_log_root_without_post_script_fails(self):
        with tempfile.TemporaryDirectory() as output_dir:
            coverage = self.make_coverage(True, output_dir)
            coverage.cmd_args.coverage_post_log_root = os.path.join(output_dir, 'sim')

            with mock.patch('Coverage.os.system') as system, self.assertRaisesRegex(
                SystemExit, '2'
            ):
                coverage()

            system.assert_not_called()


if __name__ == '__main__':
    unittest.main()
