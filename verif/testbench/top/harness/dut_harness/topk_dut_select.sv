module topk_dut_select(
  topk_ctrl_if.dut_mp      ctrl_if,
  topk_rdma_axis_if.dut_mp rdma_if,
  topk_wdma_axis_if.dut_mp wdma_if
);
`ifdef TOPK_DUT_RTL
  topk_rtl_wrap u_selected (
    .ctrl_if(ctrl_if), .rdma_if(rdma_if), .wdma_if(wdma_if)
  );
`else
  topk_proxy_wrap u_selected (
    .ctrl_if(ctrl_if), .rdma_if(rdma_if), .wdma_if(wdma_if)
  );
`endif
endmodule
