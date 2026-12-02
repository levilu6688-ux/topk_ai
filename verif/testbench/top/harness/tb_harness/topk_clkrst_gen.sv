module topk_clkrst_gen(
  output logic clk
);
  timeunit 1ns; timeprecision 1ps;
  parameter time CLK_HALF_PERIOD = 0.5ns;
  initial begin clk = 1'b0; forever #CLK_HALF_PERIOD clk = ~clk; end
endmodule
