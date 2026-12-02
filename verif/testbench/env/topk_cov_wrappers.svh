`ifndef TOPK_COV_WRAPPERS_SVH
`define TOPK_COV_WRAPPERS_SVH

class topk_cov_wrapper_base #(type ITEM = uvm_object) extends uvm_object;
  ITEM item;
  function new(string name="topk_cov_wrapper_base"); super.new(name); endfunction
  virtual function void sample(ITEM sampled_item); item = sampled_item; endfunction
endclass

class topk_job_cov_wrapper extends topk_cov_wrapper_base #(topk_job_item);
  `uvm_object_utils(topk_job_cov_wrapper)
  covergroup job_cg with function sample(
    int unsigned k,
    int unsigned n,
    bit sort_type,
    bit [1:0] out_mode,
    bit eq_dat_insert_sel
  );
    option.per_instance = 1;
    cp_k: coverpoint k {
      bins one={1}; bins beat_edge={8}; bins native_edges[]={511,512};
      bins multiround_edges[]={513,1024};
      bins near_max={32767}; bins max={32768};
      bins other={[2:510],[514:1023],[1025:32766]};
    }
    cp_n: coverpoint n {
      bins one={1}; bins below_beat={[2:7]}; bins beat={8}; bins non_aligned={[9:15]};
      bins native_edges[]={511,512,513}; bins large={[514:2097152]};
    }
    cp_sort: coverpoint sort_type { bins ascending={0}; bins descending={1}; }
    cp_mode: coverpoint out_mode { bins legal[]={0,1,2,3}; }
    cp_equal: coverpoint eq_dat_insert_sel { bins zero={0}; bins one={1}; }
    cx_sort_mode: cross cp_sort, cp_mode;
    cx_k_sort: cross cp_k, cp_sort;
    cx_equal_sort: cross cp_equal, cp_sort;
  endgroup
  function new(string name="topk_job_cov_wrapper"); super.new(name); job_cg=new; endfunction
  virtual function void sample(topk_job_item sampled_item);
    super.sample(sampled_item);
    job_cg.sample(item.k(), item.n(), item.sort_type, item.out_mode, item.eq_dat_insert_sel);
  endfunction
endclass

class topk_stream_cov_wrapper extends topk_cov_wrapper_base #(topk_axis_beat);
  `uvm_object_utils(topk_stream_cov_wrapper)
  covergroup stream_cg with function sample(topk_fp_class_e fp_class);
    option.per_instance = 1;
    cp_fp_class: coverpoint fp_class {
      bins zero      = {TOPK_FP_ZERO};
      bins denormal  = {TOPK_FP_DENORMAL};
      bins normal    = {TOPK_FP_NORMAL};
      bins infinity  = {TOPK_FP_INFINITY};
      bins nan       = {TOPK_FP_NAN};
    }
  endgroup
  function new(string name="topk_stream_cov_wrapper"); super.new(name); stream_cg=new; endfunction
  virtual function void sample(topk_axis_beat sampled_item);
    super.sample(sampled_item);
    for (int unsigned lane = 0; lane < 8; lane++)
      stream_cg.sample(classify_fp32(item.lane(lane)));
  endfunction
endclass

class topk_cov_aggregate extends uvm_object;
  `uvm_object_utils(topk_cov_aggregate)
  topk_job_cov_wrapper job_cov;
  topk_stream_cov_wrapper input_cov;
  topk_stream_cov_wrapper output_cov;
  function new(string name="topk_cov_aggregate");
    super.new(name);
    job_cov=topk_job_cov_wrapper::type_id::create("job_cov");
    input_cov=topk_stream_cov_wrapper::type_id::create("input_cov");
    output_cov=topk_stream_cov_wrapper::type_id::create("output_cov");
  endfunction
  function void sample_job(topk_job_item item); job_cov.sample(item); endfunction
  function void sample_input(topk_axis_beat item); input_cov.sample(item); endfunction
  function void sample_output(topk_axis_beat item); output_cov.sample(item); endfunction
endclass
`endif
