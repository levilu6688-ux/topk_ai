bind topk_ctrl_if topk_ctrl_checker u_topk_ctrl_checker (
  .clk(clk), .rst_n(rst_n), .compute_start(compute_start), .topk_en(topk_en),
  .maxmin_num_m1(maxmin_num_m1), .total_num_m1(total_num_m1),
  .sort_type(sort_type), .out_mode(out_mode), .eq_dat_insert_sel(eq_dat_insert_sel)
);

bind topk_rdma_axis_if topk_rdma_checker u_topk_rdma_checker (
  .clk(clk), .rst_n(rst_n), .tvalid(tvalid), .tready(tready), .tdata(tdata)
);

bind topk_wdma_axis_if topk_wdma_checker u_topk_wdma_checker (
  .clk(clk), .rst_n(rst_n), .tvalid(tvalid), .tready(tready), .tdata(tdata)
);
