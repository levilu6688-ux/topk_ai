`ifndef TOPK_WDMA_SINK_SVH
`define TOPK_WDMA_SINK_SVH
class topk_wdma_sink extends uvm_component;
  `uvm_component_utils(topk_wdma_sink)
  topk_wdma_agent_cfg cfg;
  virtual topk_wdma_axis_if vif;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_wdma_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_wdma_agent_cfg was not configured")
    vif = cfg.vif;
  endfunction
  task run_phase(uvm_phase phase);
    vif.sink_cb.tready <= 1'b0;
    while (!vif.rst_n) @(vif.sink_cb);
    forever begin
      if (vif.rst_n)
        vif.sink_cb.tready <= ($urandom_range(99) >= cfg.stall_percent);
      else
        vif.sink_cb.tready <= 1'b0;
      @(vif.sink_cb);
    end
  endtask
endclass
`endif
