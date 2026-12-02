`ifndef TOPK_CTRL_SINGLE_SEQ_SVH
`define TOPK_CTRL_SINGLE_SEQ_SVH
class topk_ctrl_single_seq extends uvm_sequence #(topk_job_item);
  `uvm_object_utils(topk_ctrl_single_seq)
  topk_job_item job;
  function new(string name = "topk_ctrl_single_seq"); super.new(name); endfunction
  task body();
    if (job == null) `uvm_fatal("NOJOB", "topk_ctrl_single_seq.job is null")
    start_item(job);
    finish_item(job);
  endtask
endclass
`endif
