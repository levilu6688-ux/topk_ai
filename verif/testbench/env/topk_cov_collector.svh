`ifndef TOPK_COV_COLLECTOR_SVH
`define TOPK_COV_COLLECTOR_SVH
class topk_cov_collector extends uvm_component;
  `uvm_component_utils(topk_cov_collector)
  uvm_analysis_imp_cov_job #(topk_job_item, topk_cov_collector) job_imp;
  uvm_analysis_imp_cov_input #(topk_axis_beat, topk_cov_collector) input_imp;
  uvm_analysis_imp_cov_output #(topk_axis_beat, topk_cov_collector) output_imp;
  topk_cov_aggregate cov;
  function new(string name, uvm_component parent);
    super.new(name, parent);
    job_imp = new("job_imp", this);
    input_imp = new("input_imp", this);
    output_imp = new("output_imp", this);
    cov = topk_cov_aggregate::type_id::create("cov");
  endfunction
  function void write_cov_job(topk_job_item item); cov.sample_job(item); endfunction
  function void write_cov_input(topk_axis_beat item); cov.sample_input(item); endfunction
  function void write_cov_output(topk_axis_beat item); cov.sample_output(item); endfunction
endclass
`endif
