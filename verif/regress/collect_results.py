#!/usr/bin/env python3
"""Collect TopK regression logs with false-green protection."""

from __future__ import annotations
import argparse
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

BANNER_RE = re.compile(r"TOPK_RESULT\s+(\S+)\s*:\s*(PASSED|FAILED)")
COUNTS_RE = re.compile(r"UVM_ERROR=(\d+)\s+UVM_FATAL=(\d+)")
SUMMARY_RE = re.compile(
    r"SUMMARY:\s*cfg_events=(\d+)\s+supported_seen=(\d+)\s+"
    r"mismatch_lanes=(\d+)\s+residual_beats=(\d+)"
)
SEED_RE = re.compile(r"ntb_random_seed\s*=\s*(\d+)")


@dataclass
class Result:
    test: str
    verdict: str
    seed: int | None
    uvm_error: int | None
    uvm_fatal: int | None
    cfg_events: int | None
    supported_seen: int | None
    mismatch_lanes: int | None
    residual_beats: int | None
    log: str


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def tests_from(path: Path) -> list[str]:
    tests = []
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.split("#", 1)[0].strip()
        if not value:
            continue
        test = value.split()[0]
        if not re.fullmatch(r"[A-Za-z_]\w*", test):
            raise ValueError(f"unsafe test name: {test}")
        tests.append(test)
    if not tests or len(tests) != len(set(tests)):
        raise ValueError("caselist must be non-empty and contain unique tests")
    return tests


def scrape(test: str, log: Path) -> Result:
    if not log.is_file():
        return Result(test, "NOLOG", None, None, None, None, None, None, None, str(log))
    text = log.read_text(encoding="latin-1", errors="replace")
    banners = list(BANNER_RE.finditer(text))
    counts = list(COUNTS_RE.finditer(text))
    summaries = list(SUMMARY_RE.finditer(text))
    seed = SEED_RE.search(text)
    verdict = "CRASH"
    if banners and counts and summaries:
        banner_test = banners[-1].group(1)
        banner = banners[-1].group(2)
        error_count = int(counts[-1].group(1))
        fatal_count = int(counts[-1].group(2))
        supported = int(summaries[-1].group(2))
        mismatch = int(summaries[-1].group(3))
        residual = int(summaries[-1].group(4))
        if banner_test != test:
            verdict = "WRONG-TEST"
        elif banner == "FAILED" or error_count or fatal_count or mismatch or residual:
            verdict = "FAIL"
        elif supported == 0:
            verdict = "NO-COMPARE"
        else:
            verdict = "PASS"
    return Result(
        test, verdict, int(seed.group(1)) if seed else None,
        int(counts[-1].group(1)) if counts else None,
        int(counts[-1].group(2)) if counts else None,
        int(summaries[-1].group(1)) if summaries else None,
        int(summaries[-1].group(2)) if summaries else None,
        int(summaries[-1].group(3)) if summaries else None,
        int(summaries[-1].group(4)) if summaries else None,
        str(log),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--caselist", type=Path, required=True)
    args = parser.parse_args()
    tests = tests_from(args.caselist)
    results = [scrape(test, args.runs_dir / test / "run.log") for test in tests]
    batch_path = args.runs_dir / "batch.json"
    if batch_path.is_file():
        batch = json.loads(batch_path.read_text(encoding="utf-8"))
        command_status = {item["test"]: item["returncode"] for item in batch.get("results", [])}
        for result in results:
            if command_status.get(result.test, 0) != 0:
                result.verdict = "COMMAND-FAIL"
    seed_file = args.runs_dir / "batch_seed.txt"
    seed = seed_file.read_text(encoding="utf-8").strip() if seed_file.is_file() else "unknown"
    lines = ["# TopK Regression Report", "", f"- Batch seed: `{seed}`", "",
             "| Test | Verdict | Seed | Errors | Fatals | Compared | Mismatch | Residual |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for item in results:
        values = (item.test, item.verdict, item.seed, item.uvm_error,
                  item.uvm_fatal, item.supported_seen,
                  item.mismatch_lanes, item.residual_beats)
        lines.append("| " + " | ".join("-" if x is None else str(x) for x in values) + " |")
    lines.extend(["", f"Result: **{sum(x.verdict == 'PASS' for x in results)}/{len(results)} passed**.", ""])
    atomic_write(args.runs_dir / "report.md", "\n".join(lines))
    atomic_write(args.runs_dir / "report.json", json.dumps({
        "seed": seed, "results": [asdict(item) for item in results]}, indent=2) + "\n")
    failed = [item.test for item in results if item.verdict != "PASS"]
    atomic_write(args.runs_dir / "failed.caselist", "".join(f"{test}\n" for test in failed))
    print(args.runs_dir / "report.md")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
