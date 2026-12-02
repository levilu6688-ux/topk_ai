`timescale 1ns/1ps
module topk_spec_tb;
  logic clk = 1'b0;
  always #5 clk = ~clk;
  logic rst_n = 1'b0;
  logic start = 1'b0;
  logic topk_en = 1'b1;
  logic [1:0] out_mode = 2'd2;
  logic [5:0] maxmin_num_m1 = 6'd4;
  logic [5:0] total_num_m1 = 6'd4;
  logic sort_type = 1'b1;
  logic eq_dat_insert_sel = 1'b0;
  logic rdma_axis_tvalid = 1'b0;
  logic rdma_axis_tready;
  logic [63:0] rdma_axis_tdata = '0;
  logic wdma_axis_tvalid;
  logic wdma_axis_tready = 1'b0;
  logic [63:0] wdma_axis_tdata;
  logic [63:0] expected [0:5];
  integer received = 0;

  topk #(
    .DW(64), .TOTAL_NUM_WIDTH(6), .CELL_SIZE(2),
    .IN_WIDTH(2), .K_PER_PASS(4)
  ) dut (.*);

  task automatic send(input logic [63:0] beat);
    @(negedge clk);
    rdma_axis_tdata = beat;
    rdma_axis_tvalid = 1'b1;
    do @(posedge clk); while (!rdma_axis_tready);
    @(negedge clk);
    rdma_axis_tvalid = 1'b0;
  endtask

  initial begin
    expected[0] = 64'h00000001_00000004; // indices 4,1
    expected[1] = 64'h40000000_7f800000; // +Inf,2
    expected[2] = 64'h00000000_00000002; // indices 2,0
    expected[3] = 64'h3f800000_40000000; // 2,1
    expected[4] = 64'h00000000_00000003; // index 3, zero padding
    expected[5] = 64'h00000000_00000000; // +0, zero padding
    repeat (3) @(negedge clk);
    rst_n = 1'b1;
    @(negedge clk);
    start = 1'b1;
    @(negedge clk);
    start = 1'b0;
    fork
      begin
        for (int p = 0; p < 2; p++) begin
          send(64'h40000000_3f800000); // 1,2
          send(64'h00000000_40000000); // 2,+0
          send(64'hdeadbeef_7f800000); // +Inf, padding
        end
      end
      begin
        for (int cycle = 0; cycle < 2000; cycle++) begin
          @(negedge clk);
          wdma_axis_tready = (cycle % 5 != 0);
          @(posedge clk);
          if (wdma_axis_tvalid && wdma_axis_tready) begin
            if (received >= 6 || wdma_axis_tdata !== expected[received])
              $fatal(1, "beat %0d: got %h expected %h", received,
                     wdma_axis_tdata, expected[received]);
            received++;
          end
          if (received == 6) break;
        end
      end
    join
    if (received != 6) $fatal(1, "timeout: got %0d of 6 beats", received);
    $display("topk_spec_tb PASS");
    $finish;
  end
endmodule
