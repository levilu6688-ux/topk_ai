interface topk_harness_if(input logic clk);
  logic rst_n;

  initial rst_n = 1'b0;

  task automatic apply_cold_reset(
    int unsigned assert_cycles = 8,
    int unsigned release_cycles = 2
  );
    rst_n <= 1'b0;
    repeat (assert_cycles) @(posedge clk);
    rst_n <= 1'b1;
    repeat (release_cycles) @(posedge clk);
  endtask

  function automatic bit reset_released();
    return rst_n === 1'b1;
  endfunction
endinterface
