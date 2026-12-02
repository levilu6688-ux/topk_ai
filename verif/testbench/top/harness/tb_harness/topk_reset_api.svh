`ifndef TOPK_RESET_API_SVH
`define TOPK_RESET_API_SVH
class topk_reset_api;
  virtual topk_harness_if vif;

  function new(virtual topk_harness_if vif);
    this.vif = vif;
  endfunction

  task cold_reset(int unsigned assert_cycles = 8,
                  int unsigned release_cycles = 2);
    vif.apply_cold_reset(assert_cycles, release_cycles);
  endtask

  function bit released();
    return vif.reset_released();
  endfunction
endclass
`endif
