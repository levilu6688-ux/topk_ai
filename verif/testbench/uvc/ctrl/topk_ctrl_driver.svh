`ifndef TOPK_CTRL_DRIVER_SVH
`define TOPK_CTRL_DRIVER_SVH
class topk_ctrl_driver extends uvm_driver #(topk_job_item);
  `uvm_component_utils(topk_ctrl_driver)
  topk_ctrl_agent_cfg cfg;
  virtual topk_ctrl_if vif;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_ctrl_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_ctrl_agent_cfg was not configured")
    vif = cfg.vif;
  endfunction
  task run_phase(uvm_phase phase);
    vif.drv_cb.compute_start <= 1'b0;
    vif.drv_cb.topk_en <= 1'b0;
    forever begin
      seq_item_port.get_next_item(req);
      while (!vif.rst_n) @(vif.drv_cb);
      vif.drv_cb.maxmin_num_m1 <= req.maxmin_num_m1;
      vif.drv_cb.total_num_m1 <= req.total_num_m1;
      vif.drv_cb.sort_type <= req.sort_type;
      vif.drv_cb.out_mode <= req.out_mode;
      vif.drv_cb.eq_dat_insert_sel <= req.eq_dat_insert_sel;
      vif.drv_cb.topk_en <= 1'b1;
      vif.drv_cb.compute_start <= 1'b1;
      @(vif.drv_cb);
      vif.drv_cb.compute_start <= 1'b0;
      seq_item_port.item_done();
    end
  endtask
endclass
`endif
