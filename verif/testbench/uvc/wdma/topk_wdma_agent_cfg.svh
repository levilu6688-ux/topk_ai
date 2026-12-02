`ifndef TOPK_WDMA_AGENT_CFG_SVH
`define TOPK_WDMA_AGENT_CFG_SVH
class topk_wdma_agent_cfg extends uvm_object;
  `uvm_object_utils(topk_wdma_agent_cfg)
  virtual topk_wdma_axis_if vif;
  uvm_active_passive_enum is_active = UVM_ACTIVE;
  rand int unsigned stall_percent = 0;
  constraint stall_c { stall_percent <= 100; }
  function new(string name = "topk_wdma_agent_cfg"); super.new(name); endfunction
endclass
`endif
