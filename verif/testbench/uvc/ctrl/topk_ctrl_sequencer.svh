`ifndef TOPK_CTRL_SEQUENCER_SVH
`define TOPK_CTRL_SEQUENCER_SVH
class topk_ctrl_sequencer extends uvm_sequencer #(topk_job_item);
  `uvm_component_utils(topk_ctrl_sequencer)
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
`endif
