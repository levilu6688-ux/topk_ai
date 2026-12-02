# Canonical order: interfaces -> shared packages -> harness API -> UVCs
# -> env -> tests -> DUT variants -> assertions/bind -> clock/top.

+incdir+../testbench/pkg
+incdir+../testbench/uvc/ctrl
+incdir+../testbench/uvc/ctrl/seq
+incdir+../testbench/uvc/rdma
+incdir+../testbench/uvc/rdma/seq
+incdir+../testbench/uvc/wdma
+incdir+../testbench/env
+incdir+../testbench/env/vseq
+incdir+../testbench/test
+incdir+../testbench/top/harness/tb_harness

# 1) Interfaces
../testbench/top/if/topk_ctrl_if.sv
../testbench/top/if/topk_rdma_axis_if.sv
../testbench/top/if/topk_wdma_axis_if.sv
../testbench/top/harness/tb_harness/topk_harness_if.sv

# 2) Shared packages
../testbench/pkg/topk_tb_pkg.sv

# 3) Harness class API
../testbench/top/harness/tb_harness/topk_harness_api_pkg.sv

# 4) UVC packages
../testbench/uvc/ctrl/topk_ctrl_agent_pkg.sv
../testbench/uvc/rdma/topk_rdma_agent_pkg.sv
../testbench/uvc/wdma/topk_wdma_agent_pkg.sv

# 5) Environment and tests
../testbench/env/topk_env_pkg.sv
../testbench/test/topk_test_pkg.sv

# 6) DUT-side structural integration
../testbench/top/harness/dut_harness/topk_rtl_wrap.sv
../testbench/top/harness/dut_harness/topk_proxy_wrap.sv
../testbench/top/harness/dut_harness/topk_dut_select.sv
../testbench/top/harness/dut_harness/topk_dut_harness.sv

# 7) Assertion modules and bind directives
../testbench/top/sva/topk_ctrl_checker.sv
../testbench/top/sva/topk_rdma_checker.sv
../testbench/top/sva/topk_wdma_checker.sv
../testbench/top/bind/topk_bind.sv

# 8) Clock and thin top
../testbench/top/harness/tb_harness/topk_clkrst_gen.sv
../testbench/top/topk_tb_top.sv
