# topk_ai verification environment

This repository contains the TopK UVM environment derived from
`D:/git_repo/npu8860_ai.wiki/topk/topk_HL_spec.md` plus LL v0.5
`topk_LL_spec.md`, and organized using the layering and
deterministic-regression patterns from `D:/git_repo/verif-harness`.

## Architecture

```text
test -> env -> ctrl / RDMA / WDMA UVCs -> interfaces -> DUT harness
                 |                                      |
                 +-> scoreboard -> coverage             +-> DUT variant
                                                        +-> bound SVA
```

The default DUT variant is a compile-only proxy. The real RTL remains
read-only and is selected only with `TOPK_DUT_RTL` after its source paths and
port map have been reviewed.

## Local checks

```powershell
python scripts/check_structure.py
python -m unittest discover -s tests -v
python -m unittest discover -s verif/regress -p "test_*.py" -v
```

## VCS flow

On a Linux host with VCS and UVM 1.2:

```sh
make -C verif/regress compile
make -C verif/regress compile DUT=1
make -C verif/regress run DUT=1 TEST=topk_smoke_test SEED=1
make -C verif/regress regress DUT=1 HARNESS_JOBS=8 HARNESS_SEED=auto
make -C verif/regress rerun-failed DUT=1
```

`compile` without `DUT=1` checks the verification architecture with the proxy.
It is not functional verification evidence. Regression results are accepted
only when the end-of-test banner exists and the scoreboard reports an engaged
comparison; missing comparison is classified as `NO-COMPARE`.

## Xrun wrapper flow

On Linux, source `scripts/setup_topk.sh`; in PowerShell, dot-source
`scripts/setup_topk.ps1`. This configures `TEST_DIR=verif/tdl`,
`FILELIST_DIR=verif/filelist`, and the other wrapper variables:

```sh
xr -l
xr -n topk_compile_smoke -ns
xr -n topk_rtl_smoke -w
```

Before the RTL run, populate both `rtl.f` (Make/VCS entry) and `rtl_xrun.f`
(xrun entry) with the reviewed source manifest.

See [TB architecture](docs/verification/tb_architecture.md),
[workflow](docs/verification/verification_workflow.md), and
[testcase list](docs/verification/testcase_list.md).
