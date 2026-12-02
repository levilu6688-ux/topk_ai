module topk_dut_harness(
  topk_harness_if            harness_if,
  topk_ctrl_if.dut_mp        ctrl_if,
  topk_rdma_axis_if.dut_mp   rdma_if,
  topk_wdma_axis_if.dut_mp   wdma_if
);
  assign ctrl_if.rst_n = harness_if.rst_n;

  topk_dut_select u_dut_select (
    .ctrl_if(ctrl_if),
    .rdma_if(rdma_if),
    .wdma_if(wdma_if)
  );
endmodule
