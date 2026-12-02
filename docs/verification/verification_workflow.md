# Verification workflow

1. Add reviewed RTL paths to `verif/filelist/rtl.f` and audit
   `topk_rtl_wrap.sv` against the DUT ports.
2. Run `python scripts/check_structure.py` locally.
3. On a Linux host with VCS/UVM 1.2, run `make -C verif/regress compile DUT=1`.
4. Complete and review the scoreboard compare/framing policy before enabling
   functional tests. A run with `supported_seen=0` is classified as
   `NO-COMPARE`, never PASS.
5. Run an isolated regression with
   `make -C verif/regress regress DUT=1 HARNESS_JOBS=<n>`.
6. Archive `batch.json`, per-test `command.json`/`run.log`, `report.json`,
   `report.md`, `failed.caselist`, simulator version and RTL revision.
7. Use `make -C verif/regress rerun-failed DUT=1`; it reuses the original
   batch seed.

The proxy variant is a compile/elaboration aid only and is not verification
evidence.
