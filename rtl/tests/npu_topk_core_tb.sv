// Standalone self-checking test; does not depend on UVM/proxy/scoreboard.
`timescale 1ns/1ps
module npu_topk_core_tb #(
  parameter int DMA_DATA_WIDTH = 256,
  parameter int RDMA_DATA_WIDTH = DMA_DATA_WIDTH,
  parameter int WDMA_DATA_WIDTH = DMA_DATA_WIDTH
);
  localparam int RDMA_LANES = RDMA_DATA_WIDTH/32;
  localparam int WDMA_LANES = WDMA_DATA_WIDTH/32;
  logic clk = 0;
  always #5 clk = ~clk;
  logic rst_n = 0, compute_start = 0, topk_en = 0;
  logic [14:0] maxmin_num_m1;
  logic [20:0] total_num_m1;
  logic sort_type, eq_dat_insert_sel;
  logic [1:0] out_mode;
  logic rdma_axis_tvalid = 0, rdma_axis_tready;
  logic [RDMA_DATA_WIDTH-1:0] rdma_axis_tdata = 0;
  logic wdma_axis_tvalid, wdma_axis_tready = 0;
  logic [WDMA_DATA_WIDTH-1:0] wdma_axis_tdata;
  npu_topk_core #(.DMA_DATA_WIDTH(DMA_DATA_WIDTH),
                  .RDMA_DATA_WIDTH(RDMA_DATA_WIDTH),
                  .WDMA_DATA_WIDTH(WDMA_DATA_WIDTH)) dut (.*);
  typedef logic [31:0] word_t;
  typedef logic [WDMA_DATA_WIDTH-1:0] beat_t;
  typedef struct packed {
    bit valid;
    word_t raw, idx;
  } ref_item_t;

  // Independent merge oracle: pointer-based queue merge, no rank matrix.
  function automatic word_t reference_key(input word_t raw);
    word_t v;
    v = raw;
    if (v[30:23] == 255 && v[22:0] != 0) v[22:0] = 0;
    if (v[30:23] == 0) v[22:0] = 0;
    if (v[30:0] == 0) return 32'h80000000;
    return v[31] ? ~v : (v ^ 32'h80000000);
  endfunction

  function automatic bit reference_ahead(input ref_item_t a, b,
                                         input bit desc, reverse_equal_index);
    word_t ak, bk;
    if (a.valid != b.valid) return a.valid;
    if (!a.valid) return 0;
    ak = reference_key(a.raw);
    bk = reference_key(b.raw);
    if (ak == bk)
      return reverse_equal_index ? a.idx > b.idx : a.idx < b.idx;
    return desc ? ak > bk : ak < bk;
  endfunction

  task automatic run_job(input int n, k, batches, mode,
                         input bit desc, before_equal, all_equal = 0,
                         tie_displacement = 0);
    word_t source_words[$];
    beat_t expected[$];
    word_t values[];
    int indices[];
    bit selected[];
    ref_item_t retained[0:127][0:3];
    ref_item_t group[0:3], combined[0:7], temporary;
    ref_item_t reference_results[$];
    ref_item_t round_results[$];
    int rounds, source_pos, received, cycles, item_index;
    int offset, group_size, old_ptr, new_ptr, padded_words;
    bit pending, stalled;
    beat_t packed_beat, held_beat;
    word_t lhs, rhs;
    bit ahead, send_value;
    rounds = (k+511)/512;
    for (int batch_id = 0; batch_id < batches; batch_id++) begin
      values = new[n];
      indices = new[n];
      selected = new[n];
      reference_results.delete();
      for (int i = 0; i < n; i++) begin
        values[i] = all_equal ? 32'h3f800000 :
                    (32'h3f000000 + word_t'((i*37+batch_id*13)%211));
        if (!all_equal) begin
          case (i%29)
            0: values[i] = 32'h7fc01234;
            1: values[i] = 32'hffc01234;
            2: values[i] = 32'h00000001;
            3: values[i] = 32'h80000001;
            4: values[i] = 32'h7f800000;
            5: values[i] = 32'hff800000;
            6: values[i] = 32'h00000000;
            7: values[i] = 32'h80000000;
            8: values[i] = 32'hbf800000;
            default: begin end
          endcase
        end
        indices[i] = i;
      end
      if (tie_displacement) begin
        // Original idx3=5 arrives at PE1 after idx4=5. DEC-005 still requires
        // idx3 ahead for eq=0 and idx4 ahead for eq=1.
        values = '{32'h42c80000,32'h42b40000,32'h42a00000,32'h40a00000,
                   32'h40a00000,32'h00000000,32'hbf800000,32'hc0000000,
                   32'h428c0000,32'h42700000,32'h42480000,32'h42200000};
      end
      for (int r = 0; r < rounds; r++) begin
        for (int i = 0; i < n; i++) source_words.push_back(values[i]);
        padded_words = ((n+RDMA_LANES-1)/RDMA_LANES)*RDMA_LANES;
        for (int i = n; i < padded_words; i++) source_words.push_back('0);
        for (int p = 0; p < 128; p++)
          for (int lane = 0; lane < 4; lane++) retained[p][lane] = '0;
        round_results.delete();
        offset = 0;
        while (offset < ((n+3)/4)*4) begin
          group_size = n-offset < 4 ? n-offset : 4;
          if (group_size < 0) group_size = 0;
          for (int lane = 0; lane < 4; lane++) begin
            group[lane] = '0;
            if (lane < group_size) begin
              group[lane].raw = values[offset+lane];
              group[lane].idx = word_t'(offset+lane);
              group[lane].valid = !selected[offset+lane];
            end
          end
          // Sequential insertion sort using global DEC-005 (value,index) order.
          for (int lane = 1; lane < 4; lane++) begin
            for (int j = lane; j > 0; j--) begin
              if (!reference_ahead(group[j],group[j-1],desc,before_equal)) break;
              temporary = group[j];
              group[j] = group[j-1];
              group[j-1] = temporary;
            end
          end
          // No cycle model required here: each PE receives groups in order.
          // Merge through all stages using two queue heads, not hardware ranks.
          for (int p = 0; p < 128; p++) begin
            old_ptr = 0;
            new_ptr = 0;
            for (int slot = 0; slot < 8; slot++) begin
              if (old_ptr == 4) combined[slot] = group[new_ptr++];
              else if (new_ptr == 4) combined[slot] = retained[p][old_ptr++];
              else if (reference_ahead(group[new_ptr],retained[p][old_ptr],
                                       desc,before_equal))
                combined[slot] = group[new_ptr++];
              else combined[slot] = retained[p][old_ptr++];
            end
            for (int lane = 0; lane < 4; lane++) begin
              retained[p][lane] = combined[lane];
              group[lane] = combined[lane+4];
            end
          end
          offset += group_size;
          if (group_size == 0) offset += 4;
        end
        for (int slot = 0; slot < 512 && r*512+slot < k; slot++) begin
          temporary = retained[slot/4][slot%4];
          if (!temporary.valid || selected[temporary.idx])
            $fatal(1,"Reference selected empty/duplicate entry");
          selected[temporary.idx] = 1;
          reference_results.push_back(temporary);
          round_results.push_back(temporary);
        end
        // LL v0.5 emits the configured segment(s) for each round before the
        // following round's first segment reaches the output port.
        for (int phase = 0; phase < (mode >= 2 ? 2 : 1); phase++) begin
          send_value = mode == 1 || (mode == 2 && phase == 1) ||
                       (mode == 3 && phase == 0);
          for (int beat_base = 0; beat_base < round_results.size();
               beat_base += WDMA_LANES) begin
            packed_beat = '0;
            for (int lane = 0; lane < WDMA_LANES; lane++) begin
              if (beat_base+lane < round_results.size())
                packed_beat[lane*32 +: 32] = send_value ?
                  round_results[beat_base+lane].raw :
                  round_results[beat_base+lane].idx;
            end
            expected.push_back(packed_beat);
          end
        end
      end
      for (int i = 1; i < n; i++) begin
        item_index = indices[i];
        for (int j = i; j > 0; j--) begin
          lhs = reference_key(values[item_index]);
          rhs = reference_key(values[indices[j-1]]);
          ahead = lhs == rhs ? (before_equal ? item_index > indices[j-1] :
                                              item_index < indices[j-1]) :
                              (desc ? lhs > rhs : lhs < rhs);
          if (!ahead) break;
          indices[j] = indices[j-1];
          indices[j-1] = item_index;
        end
      end
      // Full sort checks numeric top-K independently of local tie routing.
      for (int slot = 0; slot < k; slot++) begin
        if (reference_key(reference_results[slot].raw) != reference_key(values[indices[slot]]))
          $fatal(1,"Reference numeric top-K mismatch");
      end
      if (tie_displacement && !before_equal && reference_results[7].idx != 3)
        $fatal(1,"DEC-005 first-input-first ordering failed");
      if (tie_displacement && before_equal && reference_results[7].idx != 4)
        $fatal(1,"DEC-005 last-input-first ordering failed");
    end
    @(negedge clk);
    topk_en = 1;
    compute_start = 1;
    maxmin_num_m1 = 15'(unsigned'(k-1));
    total_num_m1 = 21'(unsigned'(n-1));
    sort_type = desc;
    eq_dat_insert_sel = before_equal;
    out_mode = 2'(unsigned'(mode));
    @(negedge clk);
    compute_start = 0;
    source_pos = 0;
    received = 0;
    cycles = 0;
    pending = 0;
    stalled = 0;
    held_beat = '0;
    while (received < expected.size()) begin
      if (!pending && source_pos < source_words.size() && $urandom_range(0,3) != 0) begin
        rdma_axis_tdata = '0;
        for (int lane = 0; lane < RDMA_LANES; lane++) begin
          if (source_pos+lane < source_words.size())
            rdma_axis_tdata[lane*32 +: 32] = source_words[source_pos+lane];
        end
        pending = 1;
      end
      rdma_axis_tvalid = pending;
      wdma_axis_tready = $urandom_range(0,3) != 0;
      @(posedge clk);
      if (rdma_axis_tvalid && rdma_axis_tready) begin
        source_pos += RDMA_LANES;
        pending = 0;
      end
      if (stalled && (!wdma_axis_tvalid || wdma_axis_tdata !== held_beat))
        $fatal(1, "Output changed under backpressure");
      stalled = wdma_axis_tvalid && !wdma_axis_tready;
      held_beat = wdma_axis_tdata;
      if (wdma_axis_tvalid && wdma_axis_tready) begin
        if (wdma_axis_tdata !== expected[received])
          $fatal(1, "N=%0d K=%0d mode=%0d beat=%0d got=%h expected=%h",
                 n, k, mode, received, wdma_axis_tdata, expected[received]);
        received++;
      end
      if (++cycles > 100000) $fatal(1, "Timeout");
      @(negedge clk);
    end
    if (source_pos < source_words.size()) $fatal(1, "Output before all input consumed");
    topk_en = 0;
    rdma_axis_tvalid = 0;
    wdma_axis_tready = 0;
    $display("PASS N=%0d K=%0d B=%0d mode=%0d desc=%0b insert_before=%0b cycles=%0d",
             n, k, batches, mode, desc, before_equal, cycles);
  endtask

  initial begin
    repeat (3) @(negedge clk);
    rst_n = 1;
    for (int mode = 0; mode < 4; mode++) begin
      run_job(1, 1, 2, mode, 0, 0);
      run_job(9, 7, 3, mode, 1, 1);
      run_job(64, 32, 2, mode, 0, 1);
    end
    run_job(600, 512, 1, 0, 1, 0);
    run_job(601, 513, 2, 2, 1, 0);
    run_job(601, 513, 2, 3, 0, 1);
    run_job(1101, 1025, 1, 2, 0, 0);
    run_job(600, 600, 1, 0, 1, 0, 1);
    run_job(600, 600, 1, 0, 1, 1, 1);
    run_job(4103, 4096, 1, 3, 1, 1);
    run_job(12, 8, 1, 0, 1, 0, 0, 1);
    run_job(12, 8, 1, 0, 1, 1, 0, 1);
    $display("TOPK_RTL_TEST_PASS");
    $finish;
  end
endmodule
