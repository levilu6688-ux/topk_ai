`ifndef TOPK_RDMA_MONITOR_SVH
`define TOPK_RDMA_MONITOR_SVH
class topk_rdma_monitor extends uvm_monitor;
  `uvm_component_utils(topk_rdma_monitor)
  topk_rdma_agent_cfg cfg;
  virtual topk_rdma_axis_if vif;
  uvm_analysis_port #(topk_axis_beat) ap;
  int unsigned cycle;
  function new(string name, uvm_component parent); super.new(name, parent); ap = new("ap", this); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_rdma_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_rdma_agent_cfg was not configured")
    vif = cfg.vif;
  endfunction
  task run_phase(uvm_phase phase);
    forever begin
      topk_axis_beat item;
      @(vif.mon_cb);
      cycle++;
      if (vif.rst_n && vif.mon_cb.tvalid && vif.mon_cb.tready) begin
        item = topk_axis_beat::type_id::create("item");
        item.data = vif.mon_cb.tdata;
        item.cycle = cycle;
        ap.write(item);
      end
    end
  endtask
endclass
`endif
