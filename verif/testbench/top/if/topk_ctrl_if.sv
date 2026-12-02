interface topk_ctrl_if(input logic clk);
  logic        rst_n;
  logic        compute_start;
  logic        topk_en;
  logic [14:0] maxmin_num_m1;
  logic [20:0] total_num_m1;
  logic        sort_type;
  logic [1:0]  out_mode;
  logic        eq_dat_insert_sel;

  clocking drv_cb @(posedge clk);
    default input #1step output #1step;
    output compute_start, topk_en, maxmin_num_m1, total_num_m1;
    output sort_type, out_mode, eq_dat_insert_sel;
  endclocking

  clocking mon_cb @(posedge clk);
    default input #1step;
    input compute_start, topk_en, maxmin_num_m1, total_num_m1;
    input sort_type, out_mode, eq_dat_insert_sel;
  endclocking

  modport dut_mp(input clk, rst_n, compute_start, topk_en, maxmin_num_m1,
                 total_num_m1, sort_type, out_mode, eq_dat_insert_sel);
  modport drv_mp(clocking drv_cb, input rst_n);
  modport mon_mp(clocking mon_cb, input rst_n);
endinterface
