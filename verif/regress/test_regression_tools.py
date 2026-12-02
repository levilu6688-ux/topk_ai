import json
import sys
import tempfile
import unittest
from pathlib import Path

REGRESS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REGRESS_DIR))

import collect_results
import run_regression


class RegressionToolsTest(unittest.TestCase):
    def test_caselist_rejects_unsafe_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            caselist = Path(tmp) / "bad.caselist"
            caselist.write_text("bad;command\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                run_regression.tests_from(caselist)

    def test_seed_file_reproduces_batch_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed_file = Path(tmp) / "seed.txt"
            seed_file.write_text("12345\n", encoding="utf-8")
            self.assertEqual(run_regression.resolve_seed("auto", seed_file), 12345)

    def test_missing_banner_is_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.log"
            log.write_text("UVM_ERROR=0 UVM_FATAL=0\n", encoding="utf-8")
            self.assertEqual(collect_results.scrape("topk_smoke_test", log).verdict, "CRASH")

    def test_unengaged_scoreboard_is_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.log"
            log.write_text(
                "ntb_random_seed=7\n"
                "TOPK_RESULT topk_smoke_test : PASSED\n"
                "  (UVM_ERROR=0  UVM_FATAL=0)\n"
                "SUMMARY: cfg_events=0 supported_seen=0 mismatch_lanes=0 residual_beats=0\n",
                encoding="utf-8",
            )
            result = collect_results.scrape("topk_smoke_test", log)
            self.assertEqual(result.verdict, "NO-COMPARE")
            self.assertEqual(result.seed, 7)

    def test_clean_engaged_compare_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.log"
            log.write_text(
                "TOPK_RESULT topk_smoke_test : PASSED\n"
                "  (UVM_ERROR=0  UVM_FATAL=0)\n"
                "SUMMARY: cfg_events=1 supported_seen=1 mismatch_lanes=0 residual_beats=0\n",
                encoding="utf-8",
            )
            self.assertEqual(collect_results.scrape("topk_smoke_test", log).verdict, "PASS")

    def test_wrong_test_banner_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.log"
            log.write_text(
                "TOPK_RESULT another_test : PASSED\n"
                "  (UVM_ERROR=0  UVM_FATAL=0)\n"
                "SUMMARY: cfg_events=1 supported_seen=1 mismatch_lanes=0 residual_beats=0\n",
                encoding="utf-8",
            )
            self.assertEqual(
                collect_results.scrape("topk_smoke_test", log).verdict,
                "WRONG-TEST",
            )


if __name__ == "__main__":
    unittest.main()
