`ifndef TOPK_CTRL_AGENT_SVH
`define TOPK_CTRL_AGENT_SVH
class topk_ctrl_agent extends uvm_agent;
  `uvm_component_utils(topk_ctrl_agent)
  topk_ctrl_agent_cfg cfg;
  topk_ctrl_sequencer sqr;
  topk_ctrl_driver drv;
  topk_ctrl_monitor mon;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_ctrl_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_ctrl_agent_cfg was not configured")
    is_active = cfg.is_active;
    uvm_config_db#(topk_ctrl_agent_cfg)::set(this, "*", "cfg", cfg);
    mon = topk_ctrl_monitor::type_id::create("mon", this);
    if (is_active == UVM_ACTIVE) begin
      sqr = topk_ctrl_sequencer::type_id::create("sqr", this);
      drv = topk_ctrl_driver::type_id::create("drv", this);
    end
  endfunction
  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    if (is_active == UVM_ACTIVE) drv.seq_item_port.connect(sqr.seq_item_export);
  endfunction
endclass
`endif
