`ifndef TOPK_RDMA_SEQUENCER_SVH
`define TOPK_RDMA_SEQUENCER_SVH
class topk_rdma_sequencer extends uvm_sequencer #(topk_axis_beat);
  `uvm_component_utils(topk_rdma_sequencer)
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
`endif
