`ifdef TOPK_DUT_RTL
module topk_rtl_wrap(
  topk_ctrl_if.dut_mp      ctrl_if,
  topk_rdma_axis_if.dut_mp rdma_if,
  topk_wdma_axis_if.dut_mp wdma_if
);
  npu_topk_core #(
    .DMA_DATA_WIDTH(256)
  ) u_dut (
    .clk               (ctrl_if.clk),
    .rst_n             (ctrl_if.rst_n),
    .compute_start     (ctrl_if.compute_start),
    .topk_en           (ctrl_if.topk_en),
    .maxmin_num_m1     (ctrl_if.maxmin_num_m1),
    .total_num_m1      (ctrl_if.total_num_m1),
    .sort_type         (ctrl_if.sort_type),
    .out_mode          (ctrl_if.out_mode),
    .eq_dat_insert_sel (ctrl_if.eq_dat_insert_sel),
    .rdma_axis_tvalid  (rdma_if.tvalid),
    .rdma_axis_tready  (rdma_if.tready),
    .rdma_axis_tdata   (rdma_if.tdata),
    .wdma_axis_tvalid  (wdma_if.tvalid),
    .wdma_axis_tready  (wdma_if.tready),
    .wdma_axis_tdata   (wdma_if.tdata)
  );
endmodule
`endif
