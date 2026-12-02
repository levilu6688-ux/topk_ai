import os
import sys
import unittest
from unittest import mock


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

import XrunObject as xrun_object_module
from XrunObject import XrunObject


class RecordingLogger:
    def __init__(self):
        self.calls = []

    def debug(self, message, **kwargs):
        if kwargs and xrun_object_module.sys.version_info < (3, 8):
            raise TypeError("_log() got an unexpected keyword argument 'stacklevel'")
        self.calls.append((message, kwargs))


class XrunObjectLoggingCompatibilityTest(unittest.TestCase):
    def make_xrun_object(self):
        obj = object.__new__(XrunObject)
        obj.log = RecordingLogger()
        return obj

    def test_beautiful_print_omits_stacklevel_on_python37(self):
        obj = self.make_xrun_object()

        with mock.patch.object(xrun_object_module.sys, 'version_info', (3, 7, 17)):
            obj.BeautifulPrint('debug', ['python37-compatible'])

        self.assertEqual(len(obj.log.calls), 3)
        self.assertTrue(all(kwargs == {} for _, kwargs in obj.log.calls))

    def test_beautiful_print_preserves_stacklevel_on_python38(self):
        obj = self.make_xrun_object()

        with mock.patch.object(xrun_object_module.sys, 'version_info', (3, 8, 0)):
            obj.BeautifulPrint('debug', ['python38-stacklevel'])

        self.assertEqual(len(obj.log.calls), 3)
        self.assertTrue(
            all(kwargs == {'stacklevel': 2} for _, kwargs in obj.log.calls)
        )


if __name__ == '__main__':
    unittest.main()
