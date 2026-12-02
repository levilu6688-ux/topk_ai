`ifndef TOPK_ENV_SVH
`define TOPK_ENV_SVH
class topk_env extends uvm_env;
  `uvm_component_utils(topk_env)
  topk_env_cfg cfg;
  topk_ctrl_agent ctrl;
  topk_rdma_agent rdma;
  topk_wdma_agent wdma;
  topk_virtual_sequencer vseqr;
  topk_scoreboard sb;
  topk_cov_collector cov;

  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    topk_ctrl_agent_cfg ctrl_cfg;
    topk_rdma_agent_cfg rdma_cfg;
    topk_wdma_agent_cfg wdma_cfg;
    super.build_phase(phase);
    if (!uvm_config_db#(topk_env_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "topk_env_cfg missing")
    if (cfg.output_stall_percent > 100)
      `uvm_fatal("BADCFG", "output_stall_percent must be in [0,100]")

    ctrl_cfg = topk_ctrl_agent_cfg::type_id::create("ctrl_cfg");
    rdma_cfg = topk_rdma_agent_cfg::type_id::create("rdma_cfg");
    wdma_cfg = topk_wdma_agent_cfg::type_id::create("wdma_cfg");
    ctrl_cfg.vif = cfg.ctrl_vif;
    rdma_cfg.vif = cfg.rdma_vif;
    wdma_cfg.vif = cfg.wdma_vif;
    wdma_cfg.stall_percent = cfg.output_stall_percent;
    uvm_config_db#(topk_ctrl_agent_cfg)::set(this, "ctrl", "cfg", ctrl_cfg);
    uvm_config_db#(topk_rdma_agent_cfg)::set(this, "rdma", "cfg", rdma_cfg);
    uvm_config_db#(topk_wdma_agent_cfg)::set(this, "wdma", "cfg", wdma_cfg);

    ctrl = topk_ctrl_agent::type_id::create("ctrl", this);
    rdma = topk_rdma_agent::type_id::create("rdma", this);
    wdma = topk_wdma_agent::type_id::create("wdma", this);
    vseqr = topk_virtual_sequencer::type_id::create("vseqr", this);
    if (cfg.enable_scoreboard) sb = topk_scoreboard::type_id::create("sb", this);
    if (cfg.enable_coverage) cov = topk_cov_collector::type_id::create("cov", this);
  endfunction

  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    vseqr.ctrl_sqr = ctrl.sqr;
    vseqr.rdma_sqr = rdma.sqr;
    if (sb != null) begin
      ctrl.mon.ap.connect(sb.job_imp);
      rdma.mon.ap.connect(sb.input_imp);
      wdma.mon.ap.connect(sb.output_imp);
    end
    if (cov != null) begin
      ctrl.mon.ap.connect(cov.job_imp);
      rdma.mon.ap.connect(cov.input_imp);
      wdma.mon.ap.connect(cov.output_imp);
    end
  endfunction
endclass
`endif
