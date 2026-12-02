`ifndef TOPK_WDMA_AGENT_SVH
`define TOPK_WDMA_AGENT_SVH
class topk_wdma_agent extends uvm_agent;
  `uvm_component_utils(topk_wdma_agent)
  topk_wdma_agent_cfg cfg;
  topk_wdma_monitor mon;
  topk_wdma_sink sink;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_wdma_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_wdma_agent_cfg was not configured")
    is_active = cfg.is_active;
    uvm_config_db#(topk_wdma_agent_cfg)::set(this, "*", "cfg", cfg);
    mon = topk_wdma_monitor::type_id::create("mon", this);
    if (is_active == UVM_ACTIVE) sink = topk_wdma_sink::type_id::create("sink", this);
  endfunction
endclass
`endif
