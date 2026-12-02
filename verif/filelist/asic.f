# Xrun adapter. FILELIST_DIR=<repo>/verif/filelist and
# IP_VERIFY_DIR=<repo>/verif are required by the wrapper.

`ifdef TOPK_DUT_RTL
-f ${FILELIST_DIR}/rtl_xrun.f
`endif

+incdir+${IP_VERIFY_DIR}/testbench/pkg
+incdir+${IP_VERIFY_DIR}/testbench/uvc/ctrl
+incdir+${IP_VERIFY_DIR}/testbench/uvc/ctrl/seq
+incdir+${IP_VERIFY_DIR}/testbench/uvc/rdma
+incdir+${IP_VERIFY_DIR}/testbench/uvc/rdma/seq
+incdir+${IP_VERIFY_DIR}/testbench/uvc/wdma
+incdir+${IP_VERIFY_DIR}/testbench/env
+incdir+${IP_VERIFY_DIR}/testbench/env/vseq
+incdir+${IP_VERIFY_DIR}/testbench/test
+incdir+${IP_VERIFY_DIR}/testbench/top/harness/tb_harness

${IP_VERIFY_DIR}/testbench/top/if/topk_ctrl_if.sv
${IP_VERIFY_DIR}/testbench/top/if/topk_rdma_axis_if.sv
${IP_VERIFY_DIR}/testbench/top/if/topk_wdma_axis_if.sv
${IP_VERIFY_DIR}/testbench/top/harness/tb_harness/topk_harness_if.sv
${IP_VERIFY_DIR}/testbench/pkg/topk_tb_pkg.sv
${IP_VERIFY_DIR}/testbench/top/harness/tb_harness/topk_harness_api_pkg.sv
${IP_VERIFY_DIR}/testbench/uvc/ctrl/topk_ctrl_agent_pkg.sv
${IP_VERIFY_DIR}/testbench/uvc/rdma/topk_rdma_agent_pkg.sv
${IP_VERIFY_DIR}/testbench/uvc/wdma/topk_wdma_agent_pkg.sv
${IP_VERIFY_DIR}/testbench/env/topk_env_pkg.sv
${IP_VERIFY_DIR}/testbench/test/topk_test_pkg.sv
${IP_VERIFY_DIR}/testbench/top/harness/dut_harness/topk_rtl_wrap.sv
${IP_VERIFY_DIR}/testbench/top/harness/dut_harness/topk_proxy_wrap.sv
${IP_VERIFY_DIR}/testbench/top/harness/dut_harness/topk_dut_select.sv
${IP_VERIFY_DIR}/testbench/top/harness/dut_harness/topk_dut_harness.sv
${IP_VERIFY_DIR}/testbench/top/sva/topk_ctrl_checker.sv
${IP_VERIFY_DIR}/testbench/top/sva/topk_rdma_checker.sv
${IP_VERIFY_DIR}/testbench/top/sva/topk_wdma_checker.sv
${IP_VERIFY_DIR}/testbench/top/bind/topk_bind.sv
${IP_VERIFY_DIR}/testbench/top/harness/tb_harness/topk_clkrst_gen.sv
${IP_VERIFY_DIR}/testbench/top/topk_tb_top.sv
