`ifndef TOPK_SMOKE_TEST_SVH
`define TOPK_SMOKE_TEST_SVH
class topk_smoke_test extends topk_base_test;
  `uvm_component_utils(topk_smoke_test)
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
  task run_phase(uvm_phase phase);
    phase.raise_objection(this);
    cfg.harness_api.reset.cold_reset(8, 2);
`ifdef TOPK_DUT_RTL
    begin
      topk_job_item job = topk_job_item::type_id::create("job");
      topk_ctrl_single_seq ctrl_seq = topk_ctrl_single_seq::type_id::create("ctrl_seq");
      topk_rdma_stream_seq rdma_seq = topk_rdma_stream_seq::type_id::create("rdma_seq");
      bit [31:0] smoke_values[16] = '{
        32'h3f800000, 32'h41100000, 32'h40400000, 32'h40e00000,
        32'h3f000000, 32'h41400000, 32'h40800000, 32'h41000000,
        32'h40000000, 32'h41200000, 32'h40a00000, 32'h40c00000,
        32'h00000000, 32'h41300000, 32'h40f00000, 32'h40900000
      };
      job.maxmin_num_m1 = 7;
      job.total_num_m1 = 15;
      job.sort_type = 1'b1;
      job.out_mode = TOPK_VALUE_ONLY;
      job.eq_dat_insert_sel = 1'b0;
      ctrl_seq.job = job;
      foreach (smoke_values[i]) rdma_seq.values.push_back(smoke_values[i]);
      ctrl_seq.start(env.vseqr.ctrl_sqr);
      rdma_seq.start(env.vseqr.rdma_sqr);
      for (int unsigned cycle = 0;
           cycle < cfg.timeout_cycles && env.sb.completed_compares == 0;
           cycle++) @(posedge cfg.ctrl_vif.clk);
      if (env.sb.completed_compares == 0)
        `uvm_error("TIMEOUT", $sformatf("no complete output after %0d cycles", cfg.timeout_cycles))
    end
`else
    `uvm_info("DUT_PROXY", "Compile-only proxy selected; functional stimulus is intentionally disabled", UVM_LOW)
`endif
    phase.drop_objection(this);
  endtask
endclass
`endif
