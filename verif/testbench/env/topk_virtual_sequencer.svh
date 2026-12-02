`ifndef TOPK_VIRTUAL_SEQUENCER_SVH
`define TOPK_VIRTUAL_SEQUENCER_SVH
class topk_virtual_sequencer extends uvm_sequencer;
  `uvm_component_utils(topk_virtual_sequencer)
  topk_ctrl_sequencer ctrl_sqr;
  topk_rdma_sequencer rdma_sqr;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
`endif
