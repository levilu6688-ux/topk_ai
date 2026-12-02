module topk_ctrl_checker(
  input logic clk,
  input logic rst_n,
  input logic compute_start,
  input logic topk_en,
  input logic [14:0] maxmin_num_m1,
  input logic [20:0] total_num_m1,
  input logic sort_type,
  input logic [1:0] out_mode,
  input logic eq_dat_insert_sel
);
  default clocking cb @(posedge clk); endclocking
  default disable iff (!rst_n);
  ap_start_requires_enable: assert property (compute_start |-> topk_en);
  ap_start_single_cycle: assert property (compute_start |=> !compute_start);
  ap_cfg_stable_during_job: assert property (
    topk_en && !$rose(compute_start) |->
    $stable({maxmin_num_m1, total_num_m1, sort_type, out_mode, eq_dat_insert_sel})
  );
  cp_start_seen: cover property (compute_start && topk_en);
endmodule
