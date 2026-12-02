`ifndef TOPK_HARNESS_API_SVH
`define TOPK_HARNESS_API_SVH
class topk_harness_api;
  topk_reset_api reset;

  function new(virtual topk_harness_if vif);
    reset = new(vif);
  endfunction
endclass
`endif
