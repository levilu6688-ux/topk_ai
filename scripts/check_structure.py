"""Deterministic architecture/filelist checks without an HDL simulator."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
VERIF = ROOT / "verif"
TB = VERIF / "testbench"

REQUIRED = [
    ROOT / ".harness-config.json",
    ROOT / "docs/verification/tb_architecture.md",
    ROOT / "docs/verification/verification_workflow.md",
    ROOT / "docs/verification/testcase_list.md",
    VERIF / "filelist/rtl.f",
    VERIF / "filelist/tb.f",
    VERIF / "filelist/sim.f",
    VERIF / "filelist/asic.f",
    VERIF / "filelist/rtl_xrun.f",
    VERIF / "tdl/topk.tdl",
    VERIF / "regress/Makefile",
    VERIF / "regress/run_regression.py",
    VERIF / "regress/collect_results.py",
    ROOT / "scripts/setup_topk.sh",
    ROOT / "scripts/setup_topk.ps1",
    TB / "top/if/topk_ctrl_if.sv",
    TB / "top/if/topk_rdma_axis_if.sv",
    TB / "top/if/topk_wdma_axis_if.sv",
    TB / "top/harness/tb_harness/topk_harness_if.sv",
    TB / "pkg/topk_tb_pkg.sv",
    TB / "top/harness/tb_harness/topk_harness_api_pkg.sv",
    TB / "uvc/ctrl/topk_ctrl_agent_pkg.sv",
    TB / "uvc/rdma/topk_rdma_agent_pkg.sv",
    TB / "uvc/wdma/topk_wdma_agent_pkg.sv",
    TB / "env/topk_env_pkg.sv",
    TB / "test/topk_test_pkg.sv",
    TB / "top/harness/dut_harness/topk_rtl_wrap.sv",
    TB / "top/harness/dut_harness/topk_proxy_wrap.sv",
    TB / "top/harness/dut_harness/topk_dut_select.sv",
    TB / "top/harness/dut_harness/topk_dut_harness.sv",
    TB / "top/sva/topk_ctrl_checker.sv",
    TB / "top/sva/topk_rdma_checker.sv",
    TB / "top/sva/topk_wdma_checker.sv",
    TB / "top/bind/topk_bind.sv",
    TB / "top/harness/tb_harness/topk_clkrst_gen.sv",
    TB / "top/topk_tb_top.sv",
]

CANONICAL_ORDER = [
    "topk_ctrl_if.sv",
    "topk_harness_if.sv",
    "topk_tb_pkg.sv",
    "topk_harness_api_pkg.sv",
    "topk_ctrl_agent_pkg.sv",
    "topk_rdma_agent_pkg.sv",
    "topk_wdma_agent_pkg.sv",
    "topk_env_pkg.sv",
    "topk_test_pkg.sv",
    "topk_rtl_wrap.sv",
    "topk_dut_select.sv",
    "topk_dut_harness.sv",
    "topk_ctrl_checker.sv",
    "topk_bind.sv",
    "topk_clkrst_gen.sv",
    "topk_tb_top.sv",
]


def source_entries(filelist: Path) -> list[Path]:
    entries = []
    for raw in filelist.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "+", "-")):
            continue
        entries.append((VERIF / "regress" / line).resolve())
    return entries


def main() -> int:
    failures = [f"missing: {path.relative_to(ROOT)}" for path in REQUIRED if not path.is_file()]
    if failures:
        print("STRUCTURE CHECK FAIL\n" + "\n".join(f"- {x}" for x in failures))
        return 1

    entries = source_entries(VERIF / "filelist/tb.f")
    for path in entries:
        if not path.is_file():
            failures.append(f"filelist target missing: {path}")
    if len(entries) != len(set(entries)):
        failures.append("tb.f contains duplicate source entries")

    names = [path.name for path in entries]
    try:
        positions = [names.index(name) for name in CANONICAL_ORDER]
        if positions != sorted(positions):
            failures.append("tb.f violates canonical dependency order")
    except ValueError as exc:
        failures.append(f"tb.f required entry absent: {exc}")

    top = (TB / "top/topk_tb_top.sv").read_text(encoding="utf-8")
    if "topk u_dut" in top or "rdma_axis_tdata" in top:
        failures.append("thin tb_top contains DUT port knowledge")
    if top.count("uvm_config_db#(topk_env_cfg)::set") != 1:
        failures.append("tb_top must publish topk_env_cfg exactly once")

    rtl_wrap = (TB / "top/harness/dut_harness/topk_rtl_wrap.sv").read_text(encoding="utf-8")
    for port in ("compute_start", "rdma_axis_tdata", "wdma_axis_tdata"):
        if port not in rtl_wrap:
            failures.append(f"RTL wrapper mapping lacks {port}")
    harness = (TB / "top/harness/dut_harness/topk_dut_harness.sv").read_text(encoding="utf-8")
    if "topk u_dut" in harness:
        failures.append("DUT harness bypasses the variant wrapper")

    bind = (TB / "top/bind/topk_bind.sv").read_text(encoding="utf-8")
    for target in ("topk_ctrl_if", "topk_rdma_axis_if", "topk_wdma_axis_if"):
        if not re.search(rf"\bbind\s+{target}\b", bind):
            failures.append(f"missing type-level bind for {target}")

    include_owners = {}
    include_dirs = []
    for raw in (VERIF / "filelist/tb.f").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("+incdir+"):
            include_dirs.append((VERIF / "regress" / line[len("+incdir+"):]).resolve())
    for package in TB.rglob("*_pkg.sv"):
        text = package.read_text(encoding="utf-8")
        for include in re.findall(r'`include\s+"([^"]+\.svh)"', text):
            if include == "uvm_macros.svh":
                continue
            include_owners.setdefault(include, []).append(package)
            if not any((directory / include).is_file() for directory in include_dirs):
                failures.append(f"unresolved include {include} from {package.relative_to(ROOT)}")
    for include, owners in include_owners.items():
        if len(owners) != 1:
            failures.append(f"{include} has {len(owners)} package owners")
    for header in TB.rglob("*.svh"):
        if header.name not in include_owners:
            failures.append(f"orphan class/header not owned by a package: {header.relative_to(ROOT)}")

    for source in TB.rglob("*.sv"):
        text = source.read_text(encoding="utf-8")
        for begin_kw, end_kw in (("module", "endmodule"),
                                 ("interface", "endinterface"),
                                 ("package", "endpackage")):
            begins = len(re.findall(rf"\b{begin_kw}\b", text))
            ends = len(re.findall(rf"\b{end_kw}\b", text))
            if begins != ends:
                failures.append(f"unbalanced {begin_kw}/{end_kw}: {source.relative_to(ROOT)}")

    sim = (VERIF / "filelist/sim.f").read_text(encoding="utf-8")
    for nested in ("-f ../filelist/rtl.f", "-f ../filelist/tb.f", "-top topk_tb_top"):
        if nested not in sim:
            failures.append(f"sim.f lacks: {nested}")

    if failures:
        print("STRUCTURE CHECK FAIL")
        print("\n".join(f"- {item}" for item in failures))
        return 1
    print(f"STRUCTURE CHECK PASS ({len(REQUIRED)} required files, {len(entries)} ordered TB entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
