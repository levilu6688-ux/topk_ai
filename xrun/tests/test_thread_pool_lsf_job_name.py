import os
import queue
import sys
import threading
import unittest
from types import SimpleNamespace


XRUN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, XRUN_DIR)

from ThreadPool import ThreadPool


class ThreadPoolLsfJobNameTest(unittest.TestCase):
    def make_pool(self):
        pool = object.__new__(ThreadPool)
        pool.lsf_job_names = {}
        return pool

    def test_cached_job_name_does_not_query_lsf(self):
        pool = self.make_pool()
        pool.lsf_job_names['123'] = 'common_special_unpack:test_unpack_smoke'
        pool.run_command = lambda *args, **kwargs: self.fail('unexpected bjobs query')

        self.assertEqual(
            pool.GetJobName('123'),
            'common_special_unpack:test_unpack_smoke',
        )

    def test_missing_job_name_returns_none_instead_of_crashing(self):
        pool = self.make_pool()
        pool.run_command = lambda *args, **kwargs: ('Job <123> is not found', '')

        self.assertIsNone(pool.GetJobName('123', retry_count=1, retry_interval=0))

    def test_lsf_submit_registers_name_before_monitoring_job_id(self):
        pool = self.make_pool()
        pool.job_queue = queue.Queue()
        pool.job_queue.put('bsub -J common_special_unpack:test_unpack_smoke run_sim')
        pool.running = True
        pool.lock = threading.Lock()
        pool.lsf_job_id = []
        pool.cmd_args = SimpleNamespace(max_parallel=1)
        pool.run_command = lambda *args, **kwargs: ('Job <123> is submitted', '')
        pool.JenkinsInfo = lambda cmd, job_id: 'common_special_unpack:test_unpack_smoke'

        pool.LsfRun(scan_time=0)

        self.assertEqual(pool.lsf_job_id, ['123'])
        self.assertEqual(
            pool.lsf_job_names['123'],
            'common_special_unpack:test_unpack_smoke',
        )

    def test_finished_job_count_tracks_every_removed_job(self):
        pool = self.make_pool()
        pool.lock = threading.Lock()
        pool.lsf_job_id = ['101', '102', '103', '104']
        pool.finish_job_num = 3

        pool.LsfSafeDelJobId([0, 2])

        self.assertEqual(pool.lsf_job_id, ['102', '104'])
        self.assertEqual(pool.finish_job_num, 5)

    def test_single_finished_job_still_increments_once(self):
        pool = self.make_pool()
        pool.lock = threading.Lock()
        pool.lsf_job_id = ['101', '102']
        pool.finish_job_num = 0

        pool.LsfSafeDelJobId([1])

        self.assertEqual(pool.lsf_job_id, ['101'])
        self.assertEqual(pool.finish_job_num, 1)


if __name__ == '__main__':
    unittest.main()
