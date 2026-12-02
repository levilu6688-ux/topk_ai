`ifndef TOPK_RDMA_DRIVER_SVH
`define TOPK_RDMA_DRIVER_SVH
class topk_rdma_driver extends uvm_driver #(topk_axis_beat);
  `uvm_component_utils(topk_rdma_driver)
  topk_rdma_agent_cfg cfg;
  virtual topk_rdma_axis_if vif;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_rdma_agent_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_rdma_agent_cfg was not configured")
    vif = cfg.vif;
  endfunction
  task run_phase(uvm_phase phase);
    vif.drv_cb.tvalid <= 1'b0;
    vif.drv_cb.tdata <= '0;
    forever begin
      seq_item_port.get_next_item(req);
      while (!vif.rst_n) @(vif.drv_cb);
      vif.drv_cb.tvalid <= 1'b1;
      vif.drv_cb.tdata <= req.data;
      do @(vif.drv_cb); while (!vif.drv_cb.tready && vif.rst_n);
      vif.drv_cb.tvalid <= 1'b0;
      seq_item_port.item_done();
    end
  endtask
endclass
`endif
