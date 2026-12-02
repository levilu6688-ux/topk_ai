`ifndef TOPK_CTRL_AGENT_CFG_SVH
`define TOPK_CTRL_AGENT_CFG_SVH
class topk_ctrl_agent_cfg extends uvm_object;
  `uvm_object_utils(topk_ctrl_agent_cfg)
  virtual topk_ctrl_if vif;
  uvm_active_passive_enum is_active = UVM_ACTIVE;
  function new(string name = "topk_ctrl_agent_cfg"); super.new(name); endfunction
endclass
`endif
