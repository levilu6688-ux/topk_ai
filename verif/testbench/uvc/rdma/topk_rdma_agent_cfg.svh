`ifndef TOPK_RDMA_AGENT_CFG_SVH
`define TOPK_RDMA_AGENT_CFG_SVH
class topk_rdma_agent_cfg extends uvm_object;
  `uvm_object_utils(topk_rdma_agent_cfg)
  virtual topk_rdma_axis_if vif;
  uvm_active_passive_enum is_active = UVM_ACTIVE;
  function new(string name = "topk_rdma_agent_cfg"); super.new(name); endfunction
endclass
`endif
