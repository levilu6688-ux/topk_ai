module topk_tb_top;
  timeunit 1ns; timeprecision 1ps;
  import uvm_pkg::*;
  import topk_harness_api_pkg::*;
  import topk_env_pkg::*;
  import topk_test_pkg::*;

  logic clk;
  topk_harness_if   harness_if(clk);
  topk_ctrl_if      ctrl_if(clk);
  topk_rdma_axis_if rdma_if(clk, harness_if.rst_n);
  topk_wdma_axis_if wdma_if(clk, harness_if.rst_n);

  topk_clkrst_gen u_clkrst(.clk(clk));
  topk_dut_harness u_harness(
    .harness_if(harness_if),
    .ctrl_if(ctrl_if),
    .rdma_if(rdma_if),
    .wdma_if(wdma_if)
  );

  initial begin
    topk_env_cfg cfg = topk_env_cfg::type_id::create("cfg");
    cfg.ctrl_vif = ctrl_if;
    cfg.rdma_vif = rdma_if;
    cfg.wdma_vif = wdma_if;
    cfg.harness_api = new(harness_if);
    uvm_config_db#(topk_env_cfg)::set(null, "uvm_test_top", "cfg", cfg);
    run_test();
  end
endmodule
