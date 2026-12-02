package topk_tb_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  typedef enum bit [1:0] {
    TOPK_INDEX_ONLY       = 2'd0,
    TOPK_VALUE_ONLY       = 2'd1,
    TOPK_INDEX_THEN_VALUE = 2'd2,
    TOPK_VALUE_THEN_INDEX = 2'd3
  } topk_out_mode_e;

  typedef enum bit [2:0] {
    TOPK_FP_ZERO,
    TOPK_FP_DENORMAL,
    TOPK_FP_NORMAL,
    TOPK_FP_INFINITY,
    TOPK_FP_NAN
  } topk_fp_class_e;

  class topk_job_item extends uvm_sequence_item;
    rand bit [14:0] maxmin_num_m1;
    rand bit [20:0] total_num_m1;
    rand bit        sort_type;
    rand bit [1:0]  out_mode;
    rand bit        eq_dat_insert_sel;

    constraint legal_shape_c {
      maxmin_num_m1 <= total_num_m1;
    }

    `uvm_object_utils_begin(topk_job_item)
      `uvm_field_int(maxmin_num_m1, UVM_ALL_ON)
      `uvm_field_int(total_num_m1, UVM_ALL_ON)
      `uvm_field_int(sort_type, UVM_ALL_ON)
      `uvm_field_int(out_mode, UVM_ALL_ON)
      `uvm_field_int(eq_dat_insert_sel, UVM_ALL_ON)
    `uvm_object_utils_end
    function new(string name = "topk_job_item"); super.new(name); endfunction
    function int unsigned k(); return int'(maxmin_num_m1) + 1; endfunction
    function int unsigned n(); return int'(total_num_m1) + 1; endfunction
  endclass

  class topk_axis_beat extends uvm_sequence_item;
    rand bit [255:0] data;
    int unsigned    cycle;
    `uvm_object_utils_begin(topk_axis_beat)
      `uvm_field_int(data, UVM_ALL_ON)
      `uvm_field_int(cycle, UVM_ALL_ON | UVM_NOCOMPARE)
    `uvm_object_utils_end
    function new(string name = "topk_axis_beat"); super.new(name); endfunction
    function bit [31:0] lane(int unsigned i);
      if (i >= 8) `uvm_fatal("LANE", "lane index must be 0..7")
      return data[i*32 +: 32];
    endfunction
  endclass

  function automatic bit [31:0] normalize_fp32(bit [31:0] value);
    bit sign;
    bit [7:0] exp;
    bit [22:0] frac;
    sign = value[31]; exp = value[30:23]; frac = value[22:0];
    if ((exp == 8'hff) && (frac != '0)) return {sign, 8'hff, 23'h0};
    if ((exp == 8'h00) && (frac != '0)) return {sign, 31'h0};
    return value;
  endfunction

  function automatic topk_fp_class_e classify_fp32(bit [31:0] value);
    bit [7:0] exp = value[30:23];
    bit [22:0] frac = value[22:0];
    if (exp == 8'hff) return (frac == '0) ? TOPK_FP_INFINITY : TOPK_FP_NAN;
    if (exp == 8'h00) return (frac == '0) ? TOPK_FP_ZERO : TOPK_FP_DENORMAL;
    return TOPK_FP_NORMAL;
  endfunction
endpackage
