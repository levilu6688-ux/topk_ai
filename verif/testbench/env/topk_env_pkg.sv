package topk_env_pkg;
  import uvm_pkg::*;
  import topk_tb_pkg::*;
  import topk_harness_api_pkg::*;
  import topk_ctrl_agent_pkg::*;
  import topk_rdma_agent_pkg::*;
  import topk_wdma_agent_pkg::*;
  `include "uvm_macros.svh"

  `uvm_analysis_imp_decl(_sb_job)
  `uvm_analysis_imp_decl(_sb_input)
  `uvm_analysis_imp_decl(_sb_output)
  `uvm_analysis_imp_decl(_cov_job)
  `uvm_analysis_imp_decl(_cov_input)
  `uvm_analysis_imp_decl(_cov_output)

  `include "topk_cov_wrappers.svh"
  `include "topk_env_cfg.svh"
  `include "topk_virtual_sequencer.svh"
  `include "topk_scoreboard.svh"
  `include "topk_cov_collector.svh"
  `include "topk_env.svh"
endpackage
