module topk_rdma_checker(
  input logic clk,
  input logic rst_n,
  input logic tvalid,
  input logic tready,
  input logic [255:0] tdata
);
  default clocking cb @(posedge clk); endclocking
  default disable iff (!rst_n);
  ap_stable_when_stalled: assert property (tvalid && !tready |=> tvalid && $stable(tdata));
  ap_known_payload: assert property (tvalid |-> !$isunknown(tdata));
  cp_transfer_seen: cover property (tvalid && tready);
  cp_stall_seen: cover property (tvalid && !tready);
endmodule
