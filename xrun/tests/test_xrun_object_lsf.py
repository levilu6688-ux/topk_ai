import os
import shlex
import sys
import unittest
from types import SimpleNamespace
from unittest import mock


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from XrunObject import XrunObject


class XrunObjectLsfCommandTest(unittest.TestCase):
    def make_xrun_object(self):
        obj = object.__new__(XrunObject)
        obj.cmd_args = SimpleNamespace(
            lsf_mem_size=None,
            lsf_queue='normal',
            lsf_job_host=None,
            zebu_sim=False,
        )
        obj.GetTmpJobTraceForder = lambda: '/output/xrun_tmp/job_err_log_trace'
        return obj

    def test_batch_mode_uses_portable_stdout_and_stderr_options(self):
        obj = self.make_xrun_object()

        with mock.patch.object(XrunObject, 'server_type', 'LOGIN_SERVER'):
            cmd = obj.LsfCfg(
                interactive=False,
                job_name='common_special_unpack:test_unpack_smoke',
                job_work_dir='/output/xrun_tmp/run',
            )

        tokens = shlex.split(cmd)
        self.assertIn('-o', tokens)
        self.assertIn('-e', tokens)
        self.assertNotIn('-oo', tokens)
        self.assertNotIn('-eo', tokens)
        self.assertIn(
            '/output/xrun_tmp/job_err_log_trace/common_special_unpack:test_unpack_smoke_out_trace.log',
            tokens,
        )
        self.assertIn(
            '/output/xrun_tmp/job_err_log_trace/common_special_unpack:test_unpack_smoke_err_trace.log',
            tokens,
        )


if __name__ == '__main__':
    unittest.main()
