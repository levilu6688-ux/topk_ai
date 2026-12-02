import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

import XrunObject as xrun_object_module
from XrunObject import XrunObject


class XrunObjectVersionRecorderTest(unittest.TestCase):
    def make_xrun_object(self):
        obj = object.__new__(XrunObject)
        obj.log = mock.Mock()
        obj.DelLog = mock.Mock()
        return obj

    def test_non_git_snapshot_records_fallback_version(self):
        obj = self.make_xrun_object()
        git_failure = SimpleNamespace(stdout='', stderr='not a git repository', returncode=128)

        with tempfile.TemporaryDirectory() as rtl_dir, tempfile.TemporaryDirectory() as ver_dir:
            with mock.patch.object(xrun_object_module.sp, 'run', return_value=git_failure):
                version = obj.VersionRecorder(rtl_dir, ver_dir)

        self.assertEqual(version, {
            'rtl': 'snapshot-no-git',
            'ver': 'snapshot-no-git',
        })
        self.assertEqual(obj.log.warning.call_count, 2)

    def test_git_worktree_keeps_real_commit(self):
        obj = self.make_xrun_object()
        git_success = SimpleNamespace(stdout='commit abc123\n', stderr='', returncode=0)

        with tempfile.TemporaryDirectory() as rtl_dir, tempfile.TemporaryDirectory() as ver_dir:
            with mock.patch.object(xrun_object_module.sp, 'run', return_value=git_success):
                version = obj.VersionRecorder(rtl_dir, ver_dir)

        self.assertEqual(version, {'rtl': 'abc123', 'ver': 'abc123'})
        obj.log.warning.assert_not_called()


if __name__ == '__main__':
    unittest.main()
