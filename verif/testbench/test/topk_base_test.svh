`ifndef TOPK_BASE_TEST_SVH
`define TOPK_BASE_TEST_SVH
class topk_base_test extends uvm_test;
  `uvm_component_utils(topk_base_test)
  topk_env env;
  topk_env_cfg cfg;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(topk_env_cfg)::get(this, "", "cfg", cfg))
      `uvm_fatal("NOCFG", "tb_top did not publish topk_env_cfg")
    uvm_config_db#(topk_env_cfg)::set(this, "env", "cfg", cfg);
    env = topk_env::type_id::create("env", this);
  endfunction

  function void report_phase(uvm_phase phase);
    uvm_report_server server = uvm_report_server::get_server();
    int unsigned errors = server.get_severity_count(UVM_ERROR);
    int unsigned fatals = server.get_severity_count(UVM_FATAL);
    int unsigned cfg_events = (env.sb == null) ? 0 : env.sb.cfg_events;
    int unsigned supported = (env.sb == null) ? 0 : env.sb.supported_seen;
    int unsigned mismatches = (env.sb == null) ? 0 : env.sb.mismatch_lanes;
    int unsigned residual = (env.sb == null) ? 0 : env.sb.residual_beats();
    string verdict = (errors == 0 && fatals == 0) ? "PASSED" : "FAILED";
    super.report_phase(phase);
    `uvm_info("TOPK_RESULT", $sformatf(
      "TOPK_RESULT %s : %s\n  (UVM_ERROR=%0d  UVM_FATAL=%0d)\nSUMMARY: cfg_events=%0d supported_seen=%0d mismatch_lanes=%0d residual_beats=%0d",
      get_type_name(), verdict, errors, fatals, cfg_events, supported, mismatches, residual), UVM_NONE)
  endfunction
endclass
`endif
