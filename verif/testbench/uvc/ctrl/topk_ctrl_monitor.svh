`ifndef TOPK_CTRL_MONITOR_SVH
`define TOPK_CTRL_MONITOR_SVH
class topk_ctrl_monitor extends uvm_monitor;
  `uvm_component_utils(topk_ctrl_monitor)
  topk_ctrl_agent_cfg cfg;
  virtual topk_ctrl_if vif;
  uvm_analysis_port #(topk_job_item) ap;
  function new(string name, uvm_component parent); super.new(name, parent); ap = new("ap", this); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_ctrl_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_ctrl_agent_cfg was not configured")
    vif = cfg.vif;
  endfunction
  task run_phase(uvm_phase phase);
    forever begin
      topk_job_item item;
      @(vif.mon_cb);
      if (vif.rst_n && vif.mon_cb.compute_start) begin
        item = topk_job_item::type_id::create("item");
        item.maxmin_num_m1 = vif.mon_cb.maxmin_num_m1;
        item.total_num_m1 = vif.mon_cb.total_num_m1;
        item.sort_type = vif.mon_cb.sort_type;
        item.out_mode = vif.mon_cb.out_mode;
        item.eq_dat_insert_sel = vif.mon_cb.eq_dat_insert_sel;
        ap.write(item);
      end
    end
  endtask
endclass
`endif
