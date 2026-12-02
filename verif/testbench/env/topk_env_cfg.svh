`ifndef TOPK_ENV_CFG_SVH
`define TOPK_ENV_CFG_SVH
class topk_env_cfg extends uvm_object;
  `uvm_object_utils(topk_env_cfg)
  virtual topk_ctrl_if ctrl_vif;
  virtual topk_rdma_axis_if rdma_vif;
  virtual topk_wdma_axis_if wdma_vif;
  topk_harness_api harness_api;
  bit enable_scoreboard = 1'b1;
  bit enable_coverage = 1'b1;
  int unsigned timeout_cycles = 100000;
  int unsigned output_stall_percent = 0;
  function new(string name = "topk_env_cfg"); super.new(name); endfunction
endclass
`endif
