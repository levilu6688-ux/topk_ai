# TopK testbench architecture

## Layer contract

```text
test -> env -> ctrl/rdma/wdma agents -> virtual interfaces
                 |                         |
                 +-> scoreboard/coverage  v
                                       DUT harness -> DUT variant
                                            |
                                            +-> bound SVA
```

- `topk_tb_top` only creates the clock, interfaces, DUT harness, environment
  configuration and calls `run_test()`.
- `tb_harness` owns reset timing and exposes it through `topk_harness_api`.
- `dut_harness` routes reset and delegates implementation selection to
  `topk_dut_select`; only `topk_rtl_wrap` knows the real DUT port names.
- Drivers own pin stimulus, monitors reconstruct accepted transfers, the
  scoreboard owns comparisons, and coverage wrappers own functional sampling.
- Assertions are compiled independently and attached through `topk_bind.sv`.

## DUT variants

The default is `topk_proxy_wrap`, which exists only to compile/elaborate the
environment. Define `TOPK_DUT_RTL` (`make compile DUT=1`) after adding the
reviewed `topk` RTL to `verif/filelist/rtl.f`. The RTL wrapper must be reviewed
again if the DUT port list changes.

## Configuration path

`topk_tb_top` publishes exactly one `topk_env_cfg` at `uvm_test_top`. The base
test forwards it to the environment. The environment derives one configuration
object per UVC and does not expose DUT hierarchy to UVM classes.

## Compilation structure

`verif/filelist/tb.f` is the canonical ordered manifest:

```text
interfaces -> shared package -> harness API -> UVC packages
-> env package -> test package -> DUT variant modules
-> SVA modules -> bind -> clock generator -> tb_top
```

All `.svh` classes are included by exactly one owning package.
