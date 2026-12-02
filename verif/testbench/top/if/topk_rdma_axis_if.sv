interface topk_rdma_axis_if(input logic clk, input logic rst_n);
  logic         tvalid;
  logic         tready;
  logic [255:0] tdata;

  clocking drv_cb @(posedge clk);
    default input #1step output #1step;
    output tvalid, tdata;
    input tready;
  endclocking
  clocking mon_cb @(posedge clk);
    default input #1step;
    input tvalid, tready, tdata;
  endclocking

  modport dut_mp(input clk, rst_n, tvalid, tdata, output tready);
  modport drv_mp(clocking drv_cb, input rst_n);
  modport mon_mp(clocking mon_cb, input rst_n);
endinterface

