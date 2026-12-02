interface topk_wdma_axis_if(input logic clk, input logic rst_n);
  logic         tvalid;
  logic         tready;
  logic [255:0] tdata;

  clocking sink_cb @(posedge clk);
    default input #1step output #1step;
    output tready;
    input tvalid, tdata;
  endclocking
  clocking mon_cb @(posedge clk);
    default input #1step;
    input tvalid, tready, tdata;
  endclocking

  modport dut_mp(input clk, rst_n, tready, output tvalid, tdata);
  modport sink_mp(clocking sink_cb, input rst_n);
  modport mon_mp(clocking mon_cb, input rst_n);
endinterface

