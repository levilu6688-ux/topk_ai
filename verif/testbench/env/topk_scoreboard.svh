`ifndef TOPK_SCOREBOARD_SVH
`define TOPK_SCOREBOARD_SVH
class topk_scoreboard extends uvm_component;
  `uvm_component_utils(topk_scoreboard)
  uvm_analysis_imp_sb_job #(topk_job_item, topk_scoreboard) job_imp;
  uvm_analysis_imp_sb_input #(topk_axis_beat, topk_scoreboard) input_imp;
  uvm_analysis_imp_sb_output #(topk_axis_beat, topk_scoreboard) output_imp;
  topk_job_item current_job;
  bit [31:0] input_values[$];
  bit [255:0] expected_beats[$];
  int unsigned cfg_events;
  int unsigned supported_seen;
  int unsigned mismatch_lanes;
  int unsigned completed_compares;
  bit compare_supported;

  function new(string name, uvm_component parent);
    super.new(name, parent);
    job_imp = new("job_imp", this);
    input_imp = new("input_imp", this);
    output_imp = new("output_imp", this);
  endfunction

  function bit comes_before(
    bit [31:0] lhs, int unsigned lhs_index,
    bit [31:0] rhs, int unsigned rhs_index,
    bit descending, bit reverse_equal_index
  );
    shortreal lhs_value = $bitstoshortreal(normalize_fp32(lhs));
    shortreal rhs_value = $bitstoshortreal(normalize_fp32(rhs));
    if (normalize_fp32(lhs) == normalize_fp32(rhs))
      return reverse_equal_index ? (lhs_index > rhs_index) :
                                   (lhs_index < rhs_index);
    return descending ? (lhs_value > rhs_value) : (lhs_value < rhs_value);
  endfunction

  function void append_words(ref bit [31:0] words[$]);
    for (int unsigned base = 0; base < words.size(); base += 8) begin
      bit [255:0] beat = '0;
      for (int unsigned lane = 0; lane < 8; lane++)
        beat[lane*32 +: 32] = words[base + lane];
      expected_beats.push_back(beat);
    end
  endfunction

  function void build_expected();
    bit [31:0] values[$];
    int unsigned indices[$];
    bit [31:0] index_words[$];
    bit [31:0] value_words[$];
    int unsigned k = current_job.k();

    foreach (input_values[i]) begin
      values.push_back(input_values[i]);
      indices.push_back(i);
    end
    for (int unsigned i = 0; i < values.size(); i++) begin
      for (int unsigned j = i + 1; j < values.size(); j++) begin
        if (comes_before(values[j], indices[j], values[i], indices[i],
                         current_job.sort_type,
                         current_job.eq_dat_insert_sel)) begin
          bit [31:0] value_swap = values[i];
          int unsigned index_swap = indices[i];
          values[i] = values[j]; values[j] = value_swap;
          indices[i] = indices[j]; indices[j] = index_swap;
        end
      end
    end
    for (int unsigned i = 0; i < k; i++) begin
      index_words.push_back(indices[i]);
      value_words.push_back(values[i]);
    end
    case (current_job.out_mode)
      TOPK_INDEX_ONLY:       append_words(index_words);
      TOPK_VALUE_ONLY:       append_words(value_words);
      TOPK_INDEX_THEN_VALUE: begin append_words(index_words); append_words(value_words); end
      TOPK_VALUE_THEN_INDEX: begin append_words(value_words); append_words(index_words); end
    endcase
    supported_seen++;
  endfunction

  function void write_sb_job(topk_job_item item);
    current_job = item;
    input_values.delete();
    expected_beats.delete();
    cfg_events++;
    // Framing is unambiguous for this first reviewed subset only.
    compare_supported = item.k() <= 512 && (item.k() % 8) == 0 &&
                        (item.n() % 8) == 0 && item.k() <= item.n();
  endfunction

  function void write_sb_input(topk_axis_beat item);
    if (current_job == null) begin
      `uvm_error("SB_PROTOCOL", "input observed before compute_start")
      return;
    end
    if (!compare_supported) return;
    for (int unsigned lane = 0; lane < 8; lane++)
      if (input_values.size() < current_job.n()) input_values.push_back(item.lane(lane));
    if (input_values.size() == current_job.n() && expected_beats.size() == 0)
      build_expected();
  endfunction

  function void write_sb_output(topk_axis_beat item);
    bit [255:0] expected;
    if (!compare_supported || expected_beats.size() == 0) begin
      `uvm_error("SB_UNEXPECTED", "output beat observed without an expected beat")
      mismatch_lanes += 8;
      return;
    end
    expected = expected_beats.pop_front();
    for (int unsigned lane = 0; lane < 8; lane++) begin
      if (item.lane(lane) !== expected[lane*32 +: 32]) begin
        mismatch_lanes++;
        `uvm_error("SB_MISMATCH", $sformatf(
          "lane %0d expected=0x%08x actual=0x%08x",
          lane, expected[lane*32 +: 32], item.lane(lane)))
      end
    end
    if (expected_beats.size() == 0) completed_compares++;
  endfunction

  function int unsigned residual_beats(); return expected_beats.size(); endfunction

  function void check_phase(uvm_phase phase);
    super.check_phase(phase);
    if (cfg_events != 0 && supported_seen == 0)
      `uvm_error("SB_NO_COMPARE", "configuration is outside the reviewed compare subset")
    if (expected_beats.size() != 0)
      `uvm_error("SB_RESIDUAL", $sformatf("%0d expected output beats were not observed", expected_beats.size()))
  endfunction
endclass
`endif
