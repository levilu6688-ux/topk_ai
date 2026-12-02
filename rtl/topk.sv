// TopK implementation for ai_spec_test/topk.md.
// Compile this file independently of the legacy npu_topk_core.sv.
`timescale 1ns/1ps
`default_nettype none

module common_special_fp_cmp #(
  parameter int SIG_WIDTH = 23,
  parameter int EXP_WIDTH = 8
) (
  input  wire [SIG_WIDTH+EXP_WIDTH:0] a,
  input  wire [SIG_WIDTH+EXP_WIDTH:0] b,
  output logic aeqb,
  output logic altb,
  output logic agtb
);
  localparam int W = 1 + EXP_WIDTH + SIG_WIDTH;
  logic [W-1:0] an, bn;
  always_comb begin
    an = a;
    bn = b;
    if ((a[SIG_WIDTH +: EXP_WIDTH] == {EXP_WIDTH{1'b1}}) &&
        (a[SIG_WIDTH-1:0] != '0)) an[SIG_WIDTH-1:0] = '0;
    if ((b[SIG_WIDTH +: EXP_WIDTH] == {EXP_WIDTH{1'b1}}) &&
        (b[SIG_WIDTH-1:0] != '0)) bn[SIG_WIDTH-1:0] = '0;
    if (a[SIG_WIDTH +: EXP_WIDTH] == '0) an[SIG_WIDTH-1:0] = '0;
    if (b[SIG_WIDTH +: EXP_WIDTH] == '0) bn[SIG_WIDTH-1:0] = '0;
    aeqb = 1'b0;
    altb = 1'b0;
    agtb = 1'b0;
    if ((an[W-2:0] == '0) && (bn[W-2:0] == '0)) aeqb = 1'b1;
    else if (an[W-1] != bn[W-1]) begin
      altb = an[W-1];
      agtb = bn[W-1];
    end else if (an[W-2:0] == bn[W-2:0]) aeqb = 1'b1;
    else if (an[W-1]) begin
      altb = an[W-2:0] > bn[W-2:0];
      agtb = an[W-2:0] < bn[W-2:0];
    end else begin
      altb = an[W-2:0] < bn[W-2:0];
      agtb = an[W-2:0] > bn[W-2:0];
    end
  end
endmodule

// Bit layout of an entry: {valid, was_retained, index, original_fp32}.
module topk_compare_matrix #(
  parameter int TOTAL_NUM_WIDTH = 22,
  parameter int CELL_SIZE = 4,
  parameter int IN_WIDTH = 4,
  parameter int CMP_MODE = 0
) (
  input  wire sort_type,
  input  wire eq_dat_insert_sel,
  input  wire [CELL_SIZE-1:0][TOTAL_NUM_WIDTH+33:0] held,
  input  wire [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] incoming,
  output wire [CELL_SIZE*IN_WIDTH-1:0] held_ahead
);
  localparam int E = TOTAL_NUM_WIDTH + 34;
  for (genvar h = 0; h < CELL_SIZE; h++) begin : g_h
    for (genvar n = 0; n < IN_WIDTH; n++) begin : g_n
      wire eq, lt, gt;
      common_special_fp_cmp u_cmp (
        .a(held[h][31:0]), .b(incoming[n][31:0]),
        .aeqb(eq), .altb(lt), .agtb(gt)
      );
      // A forwarded entry that has been retained in an earlier cell wins a
      // value tie against this cell's retained entries. Fresh inputs are
      // newer than entries already resident in this cell.
      assign held_ahead[h*IN_WIDTH+n] =
        (held[h][E-1] != incoming[n][E-1]) ? held[h][E-1] :
        (!held[h][E-1]) ? 1'b1 :
        (!eq) ? (sort_type ? gt : lt) :
        incoming[n][E-2] ? 1'b0 : !eq_dat_insert_sel;
    end
  end
endmodule

module topk_merge_router #(
  parameter int TOTAL_NUM_WIDTH = 22,
  parameter int CELL_SIZE = 4,
  parameter int IN_WIDTH = 4,
  parameter int MERGE_MODE = 0
) (
  input  wire [CELL_SIZE-1:0][TOTAL_NUM_WIDTH+33:0] held,
  input  wire [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] incoming,
  input  wire [CELL_SIZE*IN_WIDTH-1:0] held_ahead,
  output logic [CELL_SIZE-1:0][TOTAL_NUM_WIDTH+33:0] next_held,
  output logic [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] forwarded
);
  localparam int E = TOTAL_NUM_WIDTH + 34;
  localparam int M = CELL_SIZE + IN_WIDTH;
  logic [M-1:0][E-1:0] merged;
  integer rank;
  integer h, n;
  always_comb begin
    merged = '0;
    if (MERGE_MODE == 1) begin
      // Place retained entries first, then fill the remaining positions.
      for (h = 0; h < CELL_SIZE; h++) begin
        rank = h;
        for (n = 0; n < IN_WIDTH; n++)
          rank = rank + !held_ahead[h*IN_WIDTH+n];
        merged[rank] = held[h];
      end
      for (n = 0; n < IN_WIDTH; n++) begin
        rank = n;
        for (h = 0; h < CELL_SIZE; h++)
          rank = rank + held_ahead[h*IN_WIDTH+n];
        merged[rank] = incoming[n];
      end
    end else begin
      // Both rank equations produce the same ordering. Modes 0 and 2 use
      // the direct rank matrix; mode 1 is kept as a separate elaboration.
      for (n = 0; n < IN_WIDTH; n++) begin
        rank = n;
        for (h = 0; h < CELL_SIZE; h++)
          rank = rank + held_ahead[h*IN_WIDTH+n];
        merged[rank] = incoming[n];
      end
      for (h = 0; h < CELL_SIZE; h++) begin
        rank = h;
        for (n = 0; n < IN_WIDTH; n++)
          rank = rank + !held_ahead[h*IN_WIDTH+n];
        merged[rank] = held[h];
      end
    end
    for (h = 0; h < CELL_SIZE; h++) begin
      next_held[h] = merged[h];
      next_held[h][E-2] = 1'b1;
    end
    for (n = 0; n < IN_WIDTH; n++) forwarded[n] = merged[CELL_SIZE+n];
  end
endmodule

module topk_cell #(
  parameter int TOTAL_NUM_WIDTH = 22,
  parameter int CELL_SIZE = 4,
  parameter int IN_WIDTH = 4,
  parameter int CMP_MODE = 0,
  parameter int MERGE_MODE = 0
) (
  input  wire clk, rst_n, clear_all, step, clear_held,
  input  wire sort_type, eq_dat_insert_sel,
  input  wire in_valid, in_last,
  input  wire [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] in_entries,
  output logic out_valid, out_last,
  output logic [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] out_entries,
  output logic [CELL_SIZE-1:0][TOTAL_NUM_WIDTH+33:0] held_entries
);
  localparam int E = TOTAL_NUM_WIDTH + 34;
  wire [CELL_SIZE*IN_WIDTH-1:0] cmp;
  wire [CELL_SIZE-1:0][E-1:0] next_held;
  wire [IN_WIDTH-1:0][E-1:0] next_out;
  topk_compare_matrix #(
    .TOTAL_NUM_WIDTH(TOTAL_NUM_WIDTH), .CELL_SIZE(CELL_SIZE),
    .IN_WIDTH(IN_WIDTH), .CMP_MODE(CMP_MODE)
  ) u_matrix (
    .sort_type(sort_type), .eq_dat_insert_sel(eq_dat_insert_sel),
    .held(held_entries), .incoming(in_entries), .held_ahead(cmp)
  );
  topk_merge_router #(
    .TOTAL_NUM_WIDTH(TOTAL_NUM_WIDTH), .CELL_SIZE(CELL_SIZE),
    .IN_WIDTH(IN_WIDTH), .MERGE_MODE(MERGE_MODE)
  ) u_router (
    .held(held_entries), .incoming(in_entries), .held_ahead(cmp),
    .next_held(next_held), .forwarded(next_out)
  );
`ifndef SYNTHESIS
  function automatic logic [31:0] check_key(input logic [31:0] raw);
    logic [31:0] v;
    v = raw;
    if (v[30:23] == 8'hff && v[22:0] != 0) v[22:0] = 0;
    if (v[30:23] == 0) v[22:0] = 0;
    if (v[30:0] == 0) return 32'h80000000;
    return v[31] ? ~v : v ^ 32'h80000000;
  endfunction
  always @(posedge clk) begin : check_matrix
    logic [31:0] hk, nk;
    logic expected;
    if (rst_n && !clear_all && step && in_valid) begin
      for (int h = 0; h < CELL_SIZE; h++) begin
        for (int n = 0; n < IN_WIDTH; n++) begin
          if (held_entries[h][E-1] && in_entries[n][E-1]) begin
            hk = check_key(held_entries[h][31:0]);
            nk = check_key(in_entries[n][31:0]);
            if (hk != nk) expected = sort_type ? hk > nk : hk < nk;
            else expected = eq_dat_insert_sel ?
                 held_entries[h][32 +: TOTAL_NUM_WIDTH] >
                 in_entries[n][32 +: TOTAL_NUM_WIDTH] :
                 held_entries[h][32 +: TOTAL_NUM_WIDTH] <
                 in_entries[n][32 +: TOTAL_NUM_WIDTH];
            if (cmp[h*IN_WIDTH+n] !== expected)
              $fatal(1, "topk: was_retained tie invariant violated");
          end
        end
      end
    end
  end
`endif
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      held_entries <= '0;
      out_entries <= '0;
      out_valid <= 1'b0;
      out_last <= 1'b0;
    end else if (clear_all) begin
      held_entries <= '0;
      out_entries <= '0;
      out_valid <= 1'b0;
      out_last <= 1'b0;
    end else begin
      if (step) begin
        out_valid <= in_valid;
        out_last <= in_last;
        if (in_valid) begin
          held_entries <= next_held;
          out_entries <= next_out;
        end
      end
      if (clear_held) held_entries <= '0;
    end
  end
endmodule

module topk_core #(
  parameter int TOTAL_NUM_WIDTH = 22,
  parameter int CELL_SIZE = 4,
  parameter int IN_WIDTH = 4,
  parameter int K_PER_PASS = 512,
  parameter int CMP_MODE = 0,
  parameter int MERGE_MODE = 0
) (
  input  wire clk, rst_n, clear_all, step,
  input  wire sort_type, eq_dat_insert_sel,
  input  wire s_valid, s_last,
  input  wire [IN_WIDTH-1:0][TOTAL_NUM_WIDTH+33:0] s_entries,
  input  wire clear_cell,
  input  wire [((K_PER_PASS/CELL_SIZE)>1 ? $clog2(K_PER_PASS/CELL_SIZE) : 1)-1:0] cell_index,
  output wire [CELL_SIZE-1:0][TOTAL_NUM_WIDTH+33:0] cell_entries,
  output wire cell_last
);
  localparam int E = TOTAL_NUM_WIDTH + 34;
  localparam int CELLS = K_PER_PASS/CELL_SIZE;
  wire [IN_WIDTH-1:0][E-1:0] pipe_data [0:CELLS];
  wire [CELLS:0] pipe_valid, pipe_last;
  wire [CELL_SIZE-1:0][E-1:0] held [0:CELLS-1];
  assign pipe_data[0] = s_entries;
  assign pipe_valid[0] = s_valid;
  assign pipe_last[0] = s_last;
  for (genvar c = 0; c < CELLS; c++) begin : g_cells
    topk_cell #(
      .TOTAL_NUM_WIDTH(TOTAL_NUM_WIDTH), .CELL_SIZE(CELL_SIZE),
      .IN_WIDTH(IN_WIDTH), .CMP_MODE(CMP_MODE), .MERGE_MODE(MERGE_MODE)
    ) u_cell (
      .clk(clk), .rst_n(rst_n), .clear_all(clear_all), .step(step),
      .clear_held(clear_cell && (cell_index == c)),
      .sort_type(sort_type), .eq_dat_insert_sel(eq_dat_insert_sel),
      .in_valid(pipe_valid[c]), .in_last(pipe_last[c]),
      .in_entries(pipe_data[c]), .out_valid(pipe_valid[c+1]),
      .out_last(pipe_last[c+1]), .out_entries(pipe_data[c+1]),
      .held_entries(held[c])
    );
  end
  assign cell_entries = held[cell_index];
  assign cell_last = pipe_last[cell_index+1];
endmodule

module topk #(
  parameter int DW = 256,
  parameter int TOTAL_NUM_WIDTH = 22,
  parameter int CELL_SIZE = 4,
  parameter int IN_WIDTH = 4,
  parameter int K_PER_PASS = 512,
  parameter int CMP_MODE = 0,
  parameter int MERGE_MODE = 0
) (
  input  wire clk,
  input  wire rst_n,
  input  wire start,
  input  wire topk_en,
  input  wire [1:0] out_mode,
  input  wire [TOTAL_NUM_WIDTH-1:0] maxmin_num_m1,
  input  wire [TOTAL_NUM_WIDTH-1:0] total_num_m1,
  input  wire sort_type,
  input  wire eq_dat_insert_sel,
  input  wire rdma_axis_tvalid,
  output logic rdma_axis_tready,
  input  wire [DW-1:0] rdma_axis_tdata,
  output logic wdma_axis_tvalid,
  input  wire wdma_axis_tready,
  output logic [DW-1:0] wdma_axis_tdata
);
  localparam int LANES = DW/32;
  localparam int GROUPS = LANES/IN_WIDTH;
  localparam int CELLS = K_PER_PASS/CELL_SIZE;
  localparam int E = TOTAL_NUM_WIDTH+34;
  localparam int CNT_W = TOTAL_NUM_WIDTH+1;
  localparam int ITEM_W = (CNT_W+1 > $clog2(IN_WIDTH)+1) ?
                          CNT_W+1 : $clog2(IN_WIDTH)+1;
  localparam int G_W = GROUPS > 1 ? $clog2(GROUPS) : 1;
  localparam int C_W = CELLS > 1 ? $clog2(CELLS) : 1;
  localparam int L_W = $clog2(LANES+1);
  localparam int O_W = CELL_SIZE > 1 ? $clog2(CELL_SIZE) : 1;
  typedef logic [E-1:0] entry_t;
  typedef enum logic [1:0] {UNARMED, FEED, DRAIN, FINISH} phase_t;
  phase_t phase;

  logic [CNT_W-1:0] cfg_n, cfg_k, remaining_k, micro_index;
  logic [CNT_W-1:0] micro_count, pass_target;
  logic cfg_sort, cfg_eq;
  logic [1:0] cfg_mode;
  logic first_pass;
  entry_t threshold;
  logic [DW-1:0] beat_data;
  logic beat_valid;
  logic [G_W-1:0] beat_group;
  logic [C_W-1:0] read_cell_index;
  logic [O_W-1:0] read_offset;
  logic [L_W-1:0] fill_count;
  logic [DW-1:0] idx_accum, val_accum;
  logic pending;
  logic pending_value_phase;
  logic [DW-1:0] pending_idx, pending_val;

  logic [IN_WIDTH-1:0][E-1:0] presorted;
  logic [CELL_SIZE-1:0][E-1:0] tap_entries;
  logic tap_last, group_fire, last_group, core_step;
  logic core_clear, clear_cell, read_fire, read_done_cell;
  logic [O_W:0] take_count;
  logic [O_W:0] valid_in_cell;
  logic [CNT_W-1:0] read_base;
  logic [C_W:0] cell_count;
  entry_t group [0:IN_WIDTH-1];
  entry_t sort_tmp [0:IN_WIDTH-1];
  logic [ITEM_W-1:0] item_index;
  logic [31:0] item_value;

  function automatic logic [31:0] value_key(input logic [31:0] raw);
    logic [31:0] v;
    v = raw;
    if (v[30:23] == 8'hff && v[22:0] != 0) v[22:0] = 0;
    if (v[30:23] == 0) v[22:0] = 0;
    if (v[30:0] == 0) return 32'h80000000;
    return v[31] ? ~v : v ^ 32'h80000000;
  endfunction

  function automatic logic ahead(input entry_t a, input entry_t b,
                                 input logic descending, input logic eq_rev);
    logic [31:0] ak, bk;
    if (a[E-1] != b[E-1]) return a[E-1];
    ak = value_key(a[31:0]);
    bk = value_key(b[31:0]);
    if (ak != bk) return descending ? ak > bk : ak < bk;
    return eq_rev ? a[32 +: TOTAL_NUM_WIDTH] > b[32 +: TOTAL_NUM_WIDTH]
                  : a[32 +: TOTAL_NUM_WIDTH] < b[32 +: TOTAL_NUM_WIDTH];
  endfunction

  always_comb begin
    micro_count = (cfg_n >> $clog2(IN_WIDTH)) +
                  ((cfg_n & CNT_W'(IN_WIDTH-1)) != '0);
    pass_target = remaining_k > CNT_W'(K_PER_PASS) ?
                  CNT_W'(K_PER_PASS) : remaining_k;
    cell_count = (pass_target / CNT_W'(CELL_SIZE)) +
                 ((pass_target % CNT_W'(CELL_SIZE)) != 0);
    read_base = CNT_W'(read_cell_index) * CNT_W'(CELL_SIZE);
    if (pass_target > read_base + CNT_W'(CELL_SIZE))
      valid_in_cell = (O_W+1)'(CELL_SIZE);
    else valid_in_cell = (O_W+1)'(pass_target - read_base);
    take_count = valid_in_cell - {1'b0, read_offset};
    if (int'(take_count) > LANES - int'(fill_count))
      take_count = (O_W+1)'(LANES - int'(fill_count));
  end

  // The input beat is unpacked in ascending lane order. The final beat's
  // unused lanes are explicitly marked invalid before the local presort.
  always_comb begin
    for (int i = 0; i < IN_WIDTH; i++) begin
      item_index = (ITEM_W'(micro_index) * ITEM_W'(IN_WIDTH)) + ITEM_W'(i);
      item_value = beat_data[(int'(beat_group)*IN_WIDTH+i)*32 +: 32];
      group[i] = '0;
      group[i][31:0] = item_value;
      group[i][32 +: TOTAL_NUM_WIDTH] = item_index[TOTAL_NUM_WIDTH-1:0];
      group[i][E-1] = item_index < ITEM_W'(cfg_n);
      if (!first_pass && group[i][E-1] &&
          (ahead(group[i], threshold, cfg_sort, cfg_eq) ||
           ((value_key(item_value) == value_key(threshold[31:0])) &&
            (item_index[TOTAL_NUM_WIDTH-1:0] ==
             threshold[32 +: TOTAL_NUM_WIDTH]))))
        group[i][E-1] = 1'b0;
      sort_tmp[i] = group[i];
    end
    for (int i = 1; i < IN_WIDTH; i++) begin
      for (int j = i; j > 0; j--) begin
        if (ahead(sort_tmp[j], sort_tmp[j-1], cfg_sort, cfg_eq)) begin
          entry_t swap_tmp;
          swap_tmp = sort_tmp[j-1];
          sort_tmp[j-1] = sort_tmp[j];
          sort_tmp[j] = swap_tmp;
        end
      end
    end
    for (int i = 0; i < IN_WIDTH; i++) presorted[i] = sort_tmp[i];
  end

  always_comb begin
    group_fire = (phase == FEED) && beat_valid;
    last_group = group_fire && (micro_index == micro_count - CNT_W'(1));
    read_fire = (phase == DRAIN) && (read_cell_index < cell_count) &&
                tap_last && !pending && (take_count != 0);
    read_done_cell = read_fire &&
                     ({1'b0, read_offset} + take_count == valid_in_cell);
    clear_cell = read_done_cell;
    core_step = group_fire ||
                ((phase == DRAIN) && !pending &&
                 (!tap_last || read_done_cell));
    core_clear = start || ((phase == FINISH) && !pending &&
                           (fill_count == 0));

    rdma_axis_tready = 1'b0;
    wdma_axis_tvalid = 1'b0;
    wdma_axis_tdata = '0;
    if (!topk_en) begin
      rdma_axis_tready = wdma_axis_tready;
      wdma_axis_tvalid = rdma_axis_tvalid;
      wdma_axis_tdata = rdma_axis_tdata;
    end else begin
      rdma_axis_tready = !start && (phase == FEED) &&
                         (!beat_valid ||
                          (group_fire && (beat_group == G_W'(GROUPS-1)) &&
                           !last_group));
      wdma_axis_tvalid = pending;
      if (cfg_mode == 2'd1 ||
          ((cfg_mode == 2'd2) && pending_value_phase))
        wdma_axis_tdata = pending_val;
      else wdma_axis_tdata = pending_idx;
    end
  end

  topk_core #(
    .TOTAL_NUM_WIDTH(TOTAL_NUM_WIDTH), .CELL_SIZE(CELL_SIZE),
    .IN_WIDTH(IN_WIDTH), .K_PER_PASS(K_PER_PASS),
    .CMP_MODE(CMP_MODE), .MERGE_MODE(MERGE_MODE)
  ) u_core (
    .clk(clk), .rst_n(rst_n), .clear_all(core_clear), .step(core_step),
    .sort_type(cfg_sort), .eq_dat_insert_sel(cfg_eq),
    .s_valid(group_fire), .s_last(last_group), .s_entries(presorted),
    .clear_cell(clear_cell), .cell_index(read_cell_index),
    .cell_entries(tap_entries), .cell_last(tap_last)
  );

`ifndef SYNTHESIS
  initial begin
    if (DW < 64 || (DW & (DW-1)) != 0 ||
        IN_WIDTH < 2 || (IN_WIDTH & (IN_WIDTH-1)) != 0 ||
        IN_WIDTH*32 > DW || CELL_SIZE < 1 || CELL_SIZE*32 > DW ||
        TOTAL_NUM_WIDTH < 1 || TOTAL_NUM_WIDTH > 32 ||
        K_PER_PASS < CELL_SIZE || K_PER_PASS % CELL_SIZE != 0 ||
        CMP_MODE < 0 || CMP_MODE > 2 || MERGE_MODE < 0 || MERGE_MODE > 2 ||
        (CMP_MODE == 1 && IN_WIDTH < 3) ||
        (CMP_MODE == 2 && CELL_SIZE < 3))
      $fatal(1, "topk: illegal elaboration parameters");
  end

  // Check the complete ordering across cells and across repeated passes.
  entry_t previous_result;
  logic previous_valid;
  always @(posedge clk or negedge rst_n) begin : check_result_order
    entry_t last_seen;
    logic have_last;
    if (!rst_n) begin
      previous_result <= '0;
      previous_valid <= 1'b0;
    end else if (start || ((phase == FINISH) && !pending &&
                           (fill_count == 0))) begin
      previous_result <= '0;
      previous_valid <= 1'b0;
    end else if (read_fire) begin
      last_seen = previous_result;
      have_last = previous_valid;
      for (int j = 0; j < CELL_SIZE; j++) begin
        if (j < int'(take_count)) begin
          if (!tap_entries[int'(read_offset)+j][E-1])
            $fatal(1, "topk: invalid entry in requested output range");
          if (have_last && !ahead(last_seen,
                                  tap_entries[int'(read_offset)+j],
                                  cfg_sort, cfg_eq))
            $fatal(1, "topk: output order violation");
          last_seen = tap_entries[int'(read_offset)+j];
          have_last = 1'b1;
        end
      end
      previous_result <= last_seen;
      previous_valid <= have_last;
    end
  end
`endif

  always_ff @(posedge clk or negedge rst_n) begin : control
    if (!rst_n) begin
      phase <= UNARMED;
      cfg_n <= '0;
      cfg_k <= '0;
      remaining_k <= '0;
      cfg_sort <= 1'b0;
      cfg_eq <= 1'b0;
      cfg_mode <= '0;
      first_pass <= 1'b1;
      threshold <= '0;
      micro_index <= '0;
      beat_data <= '0;
      beat_valid <= 1'b0;
      beat_group <= '0;
      read_cell_index <= '0;
      read_offset <= '0;
      fill_count <= '0;
      idx_accum <= '0;
      val_accum <= '0;
      pending <= 1'b0;
      pending_value_phase <= 1'b0;
      pending_idx <= '0;
      pending_val <= '0;
    end else if (start) begin
      // start is legal only when the module is idle (as required by spec).
      cfg_n <= {1'b0, total_num_m1} + CNT_W'(1);
      cfg_k <= {1'b0, maxmin_num_m1} + CNT_W'(1);
      remaining_k <= {1'b0, maxmin_num_m1} + CNT_W'(1);
      cfg_sort <= sort_type;
      cfg_eq <= eq_dat_insert_sel;
      cfg_mode <= out_mode;
      phase <= FEED;
      first_pass <= 1'b1;
      threshold <= '0;
      micro_index <= '0;
      beat_valid <= 1'b0;
      beat_group <= '0;
      read_cell_index <= '0;
      read_offset <= '0;
      fill_count <= '0;
      idx_accum <= '0;
      val_accum <= '0;
      pending <= 1'b0;
      pending_value_phase <= 1'b0;
    end else if (!topk_en) begin
      phase <= UNARMED;
      beat_valid <= 1'b0;
      pending <= 1'b0;
    end else begin
      if (pending && wdma_axis_tready) begin
        if (cfg_mode == 2'd2 && !pending_value_phase)
          pending_value_phase <= 1'b1;
        else begin
          pending <= 1'b0;
          pending_value_phase <= 1'b0;
        end
      end

      if (phase == FEED) begin
        if (group_fire) begin
          if (last_group) begin
            phase <= DRAIN;
            beat_valid <= 1'b0;
            beat_group <= '0;
            read_cell_index <= '0;
            read_offset <= '0;
          end else begin
            micro_index <= micro_index + CNT_W'(1);
            if (beat_group == G_W'(GROUPS-1)) begin
              beat_group <= '0;
              beat_valid <= 1'b0;
            end else beat_group <= beat_group + G_W'(1);
          end
        end
        if (rdma_axis_tvalid && rdma_axis_tready) begin
          beat_data <= rdma_axis_tdata;
          beat_valid <= 1'b1;
          beat_group <= '0;
        end
      end

      if (read_fire) begin : capture_output
        logic [DW-1:0] next_idx, next_val;
        next_idx = idx_accum;
        next_val = val_accum;
        for (int j = 0; j < CELL_SIZE; j++) begin
          if (j < int'(take_count)) begin
            next_idx[(int'(fill_count)+j)*32 +: 32] =
              32'(tap_entries[int'(read_offset)+j][32 +: TOTAL_NUM_WIDTH]);
            next_val[(int'(fill_count)+j)*32 +: 32] =
              tap_entries[int'(read_offset)+j][31:0];
          end
        end
        if (int'(fill_count) + int'(take_count) == LANES) begin
          pending_idx <= next_idx;
          pending_val <= next_val;
          pending <= 1'b1;
          pending_value_phase <= 1'b0;
          idx_accum <= '0;
          val_accum <= '0;
          fill_count <= '0;
        end else begin
          idx_accum <= next_idx;
          val_accum <= next_val;
          fill_count <= L_W'(int'(fill_count)+int'(take_count));
        end
        if (read_done_cell) begin
          read_offset <= '0;
          if ({1'b0, read_cell_index} + (C_W+1)'(1) == cell_count) begin
            if (remaining_k > CNT_W'(K_PER_PASS)) begin
              threshold <= tap_entries[CELL_SIZE-1];
              remaining_k <= remaining_k - CNT_W'(K_PER_PASS);
              first_pass <= 1'b0;
              micro_index <= '0;
              beat_valid <= 1'b0;
              beat_group <= '0;
              read_cell_index <= '0;
              phase <= FEED;
            end else phase <= FINISH;
          end else read_cell_index <= read_cell_index + C_W'(1);
        end else read_offset <= read_offset + O_W'(take_count);
      end

      if (phase == FINISH) begin
        if (!pending && fill_count != 0) begin
          pending_idx <= idx_accum;
          pending_val <= val_accum;
          pending <= 1'b1;
          pending_value_phase <= 1'b0;
          idx_accum <= '0;
          val_accum <= '0;
          fill_count <= '0;
        end else if (!pending && fill_count == 0) begin
          phase <= FEED;
          remaining_k <= cfg_k;
          first_pass <= 1'b1;
          threshold <= '0;
          micro_index <= '0;
          beat_valid <= 1'b0;
          beat_group <= '0;
          read_cell_index <= '0;
          read_offset <= '0;
        end
      end
    end
  end
endmodule
`default_nettype wire
