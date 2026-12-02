module topk_proxy_wrap(
  topk_ctrl_if.dut_mp      ctrl_if,
  topk_rdma_axis_if.dut_mp rdma_if,
  topk_wdma_axis_if.dut_mp wdma_if
);
  // Compile-only fallback used until the reviewed RTL is available.
  assign rdma_if.tready = 1'b0;
  assign wdma_if.tvalid = 1'b0;
  assign wdma_if.tdata  = '0;
endmodule
