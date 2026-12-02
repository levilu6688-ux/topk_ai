// TopK LL specification v0.5 -- streaming-output implementation.
`timescale 1ns/1ps
`default_nettype none
module npu_topk_core #(
  parameter int unsigned DMA_DATA_WIDTH  = 256,
  parameter int unsigned RDMA_DATA_WIDTH = DMA_DATA_WIDTH,
  parameter int unsigned WDMA_DATA_WIDTH = DMA_DATA_WIDTH
) (
  input  logic                       clk,
  input  logic                       rst_n,
  input  logic                       compute_start,
  input  logic                       topk_en,
  input  logic [14:0]                maxmin_num_m1,
  input  logic [20:0]                total_num_m1,
  input  logic                       sort_type,
  input  logic [1:0]                 out_mode,
  input  logic                       eq_dat_insert_sel,
  input  logic                       rdma_axis_tvalid,
  output logic                       rdma_axis_tready,
  input  logic [RDMA_DATA_WIDTH-1:0] rdma_axis_tdata,
  output logic                       wdma_axis_tvalid,
  input  logic                       wdma_axis_tready,
  output logic [WDMA_DATA_WIDTH-1:0] wdma_axis_tdata
);
  localparam int PE_COUNT       = 128;
  localparam int ROUND_SIZE     = 512;
  localparam int RDMA_LANES     = RDMA_DATA_WIDTH >= 128 ? RDMA_DATA_WIDTH/32 : 4;
  localparam int WDMA_LANES     = WDMA_DATA_WIDTH >= 128 ? WDMA_DATA_WIDTH/32 : 4;
  localparam int RDMA_LANE_BITS = $clog2(RDMA_LANES+1);
  localparam int WDMA_FILL_BITS = $clog2(WDMA_LANES+1);

  // LL v0.5 entry: idx[31] is valid; idx[30:0] is the batch-local index.
  typedef struct packed {
    logic [31:0] val;
    logic [31:0] idx;
  } entry_t;
  typedef enum logic [1:0] {IDLE, ROUND_INIT, IN_PROC, WAVE} state_t;

  state_t state;
  logic [15:0] cfg_k;
  logic [21:0] cfg_n;
  logic        cfg_descending;
  logic [1:0]  cfg_mode;
  logic        cfg_reverse_equal_index;
  logic [6:0]  num_rounds;
  logic [5:0]  round_idx;
  logic [9:0]  round_k;
  logic [19:0] group_total;
  logic [19:0] group_count;
  logic [7:0]  wave_cnt;

  logic [RDMA_DATA_WIDTH-1:0] beat_reg;
  logic                        beat_valid;
  logic [RDMA_LANE_BITS-1:0]   beat_lane;
  entry_t narrow_group [0:3];
  logic group_fire;

  entry_t sort_l1 [0:3];
  entry_t sort_l2 [0:3];
  entry_t sort_l3 [0:3];
  entry_t sort_l1_next [0:3];
  entry_t sort_l2_next [0:3];
  entry_t sort_l3_next [0:3];
  logic sort_v1, sort_v2, sort_v3;

  entry_t my_val [0:PE_COUNT-1][0:3];
  entry_t dout_reg [0:PE_COUNT-1][0:3];
  logic [PE_COUNT-1:0] dout_valid;
  entry_t pe_input [0:PE_COUNT-1][0:3];
  logic [PE_COUNT-1:0] pe_input_valid;
  entry_t pe_merged [0:PE_COUNT-1][0:7];
  entry_t threshold;

  logic tap_due;
  logic [6:0] tap_pe;
  logic [9:0] tap_pe_count;
  logic [2:0] tap_word_count;
  logic [31:0] tap_first_word [0:3];
  logic [31:0] tap_second_word [0:3];
  logic [31:0] second_buf [0:ROUND_SIZE-1];

  logic [WDMA_DATA_WIDTH-1:0] direct_accum;
  logic [WDMA_FILL_BITS-1:0] direct_fill;
  logic direct_pending;
  logic direct_pending_last;
  logic [WDMA_DATA_WIDTH-1:0] direct_pending_data;
  logic second_waiting;
  logic second_active;
  logic [9:0] second_count;
  logic [9:0] second_pos;
  logic [WDMA_DATA_WIDTH-1:0] second_data;

  logic output_blocked;
  logic collector_conflict;
  logic global_stall;
  logic datapath_step;
  logic chain_init;
  logic tap_fire;

  function automatic logic [31:0] normalize(input logic [31:0] value);
    if (value[30:23] == 8'hff && value[22:0] != 0)
      return {value[31], 8'hff, 23'b0};
    if (value[30:23] == 0 && value[22:0] != 0)
      return {value[31], 31'b0};
    return value;
  endfunction

  function automatic logic [31:0] ordered_key(input logic [31:0] value);
    logic [31:0] normalized;
    normalized = normalize(value);
    if (normalized[30:0] == 0) return 32'h80000000;
    return normalized[31] ? ~normalized : (normalized ^ 32'h80000000);
  endfunction

  // Inclusive ordering is intentional: identical entries keep the first
  // argument (my_val / left CS input) ahead, as required by tie_e.
  function automatic logic before_or_tie(
    input entry_t a, input entry_t b,
    input logic desc, input logic reverse_equal_index
  );
    logic [31:0] ak, bk;
    if (a.idx[31] != b.idx[31]) return a.idx[31] > b.idx[31];
    ak = ordered_key(a.val);
    bk = ordered_key(b.val);
    if (ak != bk) return desc ? ak > bk : ak < bk;
    if (reverse_equal_index)
      return a.idx[30:0] >= b.idx[30:0];
    return a.idx[30:0] <= b.idx[30:0];
  endfunction

  function automatic logic masked_by_threshold(
    input entry_t candidate, input entry_t thr,
    input logic desc, input logic reverse_equal_index
  );
    logic [31:0] ck, tk;
    ck = ordered_key(candidate.val);
    tk = ordered_key(thr.val);
    if (ck != tk) return desc ? ck > tk : ck < tk;
    if (reverse_equal_index)
      return candidate.idx[30:0] >= thr.idx[30:0];
    return candidate.idx[30:0] <= thr.idx[30:0];
  endfunction

  function automatic entry_t worst_entry(input logic desc);
    entry_t result;
    result.val = desc ? 32'hff800000 : 32'h7f800000;
    result.idx = 32'b0;
    return result;
  endfunction

  function automatic logic [127:0] compare_swap(
    input entry_t a, input entry_t b,
    input logic desc, input logic reverse_equal_index
  );
    if (before_or_tie(a, b, desc, reverse_equal_index))
      return {a, b};
    return {b, a};
  endfunction

  always_comb begin : config_derived
    logic [15:0] consumed;
    consumed = {1'b0, round_idx, 9'b0};
    if (cfg_k - consumed > 16'd512)
      round_k = 10'd512;
    else
      round_k = 10'(cfg_k - consumed);
    group_total = 20'((cfg_n + 3) >> 2);
    tap_pe_count = 10'((round_k + 3) >> 2);
  end

  always_comb begin : narrow_comb
    logic [21:0] item_index;
    for (int lane = 0; lane < 4; lane++) begin
      item_index = ({2'b0, group_count} << 2) + 22'(unsigned'(lane));
      narrow_group[lane].val = beat_reg[(int'(beat_lane)+lane)*32 +: 32];
      narrow_group[lane].idx = {1'b1, 9'b0, item_index};
      if (item_index >= cfg_n)
        narrow_group[lane].idx[31] = 1'b0;
      else if (round_idx != 0 &&
               masked_by_threshold(narrow_group[lane], threshold,
                                   cfg_descending,
                                   cfg_reverse_equal_index))
        narrow_group[lane].idx[31] = 1'b0;
    end
  end

  // Three registered levels of the 5-CS sort4 network.
  always_comb begin : sort4_comb
    {sort_l1_next[0], sort_l1_next[1]} =
      compare_swap(narrow_group[0], narrow_group[1], cfg_descending,
                   cfg_reverse_equal_index);
    {sort_l1_next[2], sort_l1_next[3]} =
      compare_swap(narrow_group[2], narrow_group[3], cfg_descending,
                   cfg_reverse_equal_index);
    {sort_l2_next[0], sort_l2_next[2]} =
      compare_swap(sort_l1[0], sort_l1[2], cfg_descending,
                   cfg_reverse_equal_index);
    {sort_l2_next[1], sort_l2_next[3]} =
      compare_swap(sort_l1[1], sort_l1[3], cfg_descending,
                   cfg_reverse_equal_index);
    sort_l3_next[0] = sort_l2[0];
    sort_l3_next[3] = sort_l2[3];
    {sort_l3_next[1], sort_l3_next[2]} =
      compare_swap(sort_l2[1], sort_l2[2], cfg_descending,
                   cfg_reverse_equal_index);
  end

  for (genvar p = 0; p < PE_COUNT; p++) begin : g_pe_comb
    logic [3:0][3:0] cmp;
    always_comb begin : merge
      int rank_b, rank_m;
      pe_input_valid[p] = p == 0 ? sort_v3 : dout_valid[p-1];
      for (int lane = 0; lane < 4; lane++)
        pe_input[p][lane] = p == 0 ? sort_l3[lane] : dout_reg[p-1][lane];
      for (int slot = 0; slot < 8; slot++) pe_merged[p][slot] = worst_entry(cfg_descending);
      for (int j = 0; j < 4; j++)
        for (int i = 0; i < 4; i++)
          cmp[j][i] = before_or_tie(my_val[p][i], pe_input[p][j],
                                    cfg_descending,
                                    cfg_reverse_equal_index);
      for (int j = 0; j < 4; j++) begin
        rank_b = j;
        for (int i = 0; i < 4; i++) rank_b += int'(cmp[j][i]);
        pe_merged[p][rank_b] = pe_input[p][j];
      end
      for (int i = 0; i < 4; i++) begin
        rank_m = i + 4;
        for (int j = 0; j < 4; j++) rank_m -= int'(cmp[j][i]);
        pe_merged[p][rank_m] = my_val[p][i];
      end
    end
  end

  always_comb begin : tap_comb
    tap_due = state == WAVE && wave_cnt >= 8'd3 && wave_cnt <= 8'd130 &&
              (wave_cnt - 8'd3) < tap_pe_count;
    tap_pe = 7'(wave_cnt - 8'd3);
    tap_word_count = 0;
    for (int lane = 0; lane < 4; lane++) begin
      tap_first_word[lane] = cfg_mode == 2'd0 || cfg_mode == 2'd2 ?
                             {1'b0, my_val[tap_pe][lane].idx[30:0]} :
                             my_val[tap_pe][lane].val;
      tap_second_word[lane] = cfg_mode == 2'd2 ?
                              my_val[tap_pe][lane].val :
                              {1'b0, my_val[tap_pe][lane].idx[30:0]};
      if ((int'(tap_pe)*4 + lane) < int'(round_k)) tap_word_count++;
    end
  end

  always_comb begin : output_comb
    second_data = '0;
    for (int lane = 0; lane < WDMA_LANES; lane++)
      if (int'(second_pos) + lane < int'(second_count))
        second_data[lane*32 +: 32] = second_buf[int'(second_pos)+lane];
    wdma_axis_tvalid = second_active || direct_pending;
    wdma_axis_tdata = second_active ? second_data : direct_pending_data;
    output_blocked = wdma_axis_tvalid && !wdma_axis_tready;
    // A previous round's second segment owns its buffer until drained.
    collector_conflict = tap_due && second_active;
    global_stall = output_blocked || collector_conflict;
    tap_fire = tap_due && !global_stall;
    chain_init = state == ROUND_INIT && !global_stall;
    group_fire = state == IN_PROC && beat_valid && !global_stall;
    datapath_step = !global_stall && (state == WAVE || group_fire);
    rdma_axis_tready = topk_en && !compute_start && !global_stall &&
      ((state == ROUND_INIT && !beat_valid) ||
       (state == IN_PROC && (!beat_valid ||
        (group_fire && group_count + 1 < group_total &&
         int'(beat_lane)+4 >= RDMA_LANES))));
  end

  always_ff @(posedge clk or negedge rst_n) begin : ctrl_and_narrow
    if (!rst_n) begin
      state <= IDLE;
      cfg_k <= 0;
      cfg_n <= 0;
      cfg_descending <= 0;
      cfg_mode <= 0;
      cfg_reverse_equal_index <= 0;
      num_rounds <= 0;
      round_idx <= 0;
      group_count <= 0;
      wave_cnt <= 0;
      beat_reg <= 0;
      beat_valid <= 0;
      beat_lane <= 0;
      threshold <= '0;
    end else if (!topk_en) begin
      state <= IDLE;
      round_idx <= 0;
      group_count <= 0;
      wave_cnt <= 0;
      beat_valid <= 0;
      beat_lane <= 0;
      threshold <= '0;
    end else if (compute_start) begin
      cfg_k <= {1'b0, maxmin_num_m1} + 16'd1;
      cfg_n <= {1'b0, total_num_m1} + 22'd1;
      cfg_descending <= sort_type;
      cfg_mode <= out_mode;
      cfg_reverse_equal_index <= eq_dat_insert_sel;
      num_rounds <= 7'((({1'b0, maxmin_num_m1} + 16'd1) + 16'd511) >> 9);
      round_idx <= 0;
      group_count <= 0;
      wave_cnt <= 0;
      beat_valid <= 0;
      beat_lane <= 0;
      threshold <= '0;
      state <= ROUND_INIT;
    end else if (!global_stall) begin
      case (state)
        ROUND_INIT: begin
          group_count <= 0;
          wave_cnt <= 0;
          beat_lane <= 0;
          if (rdma_axis_tvalid && rdma_axis_tready) begin
            beat_reg <= rdma_axis_tdata;
            beat_valid <= 1'b1;
          end else beat_valid <= 1'b0;
          state <= IN_PROC;
        end
        IN_PROC: begin
          if (group_fire) begin
            if (group_count + 1 >= group_total) begin
              group_count <= group_count;
              beat_valid <= 1'b0;
              beat_lane <= 0;
              wave_cnt <= 0;
              state <= WAVE;
            end else begin
              group_count <= group_count + 1'b1;
              if (int'(beat_lane) + 4 >= RDMA_LANES) begin
                beat_valid <= 1'b0;
                beat_lane <= 0;
              end else beat_lane <= RDMA_LANE_BITS'(unsigned'(int'(beat_lane)+4));
            end
          end
          if (rdma_axis_tvalid && rdma_axis_tready) begin
            beat_reg <= rdma_axis_tdata;
            beat_valid <= 1'b1;
            beat_lane <= 0;
          end
        end
        WAVE: begin
          if (wave_cnt == 8'd130) begin
            threshold <= my_val[PE_COUNT-1][3];
            wave_cnt <= 0;
            if (int'(round_idx) + 1 >= int'(num_rounds)) begin
              round_idx <= 0;
              state <= IDLE;
            end else begin
              round_idx <= round_idx + 1'b1;
              state <= ROUND_INIT;
            end
          end else wave_cnt <= wave_cnt + 1'b1;
        end
        default: state <= IDLE;
      endcase
    end
  end

  always_ff @(posedge clk or negedge rst_n) begin : sort4_regs
    if (!rst_n || !topk_en || compute_start) begin
      sort_v1 <= 0;
      sort_v2 <= 0;
      sort_v3 <= 0;
      for (int lane = 0; lane < 4; lane++) begin
        sort_l1[lane] <= '0;
        sort_l2[lane] <= '0;
        sort_l3[lane] <= '0;
      end
    end else if (chain_init) begin
      sort_v1 <= 0;
      sort_v2 <= 0;
      sort_v3 <= 0;
    end else if (datapath_step) begin
      sort_v1 <= group_fire;
      sort_v2 <= sort_v1;
      sort_v3 <= sort_v2;
      if (group_fire)
        for (int lane = 0; lane < 4; lane++) sort_l1[lane] <= sort_l1_next[lane];
      if (sort_v1)
        for (int lane = 0; lane < 4; lane++) sort_l2[lane] <= sort_l2_next[lane];
      if (sort_v2)
        for (int lane = 0; lane < 4; lane++) sort_l3[lane] <= sort_l3_next[lane];
    end
  end

  for (genvar p = 0; p < PE_COUNT; p++) begin : g_pe_regs
    always_ff @(posedge clk or negedge rst_n) begin
      if (!rst_n || !topk_en || compute_start) begin
        dout_valid[p] <= 1'b0;
        for (int lane = 0; lane < 4; lane++) begin
          my_val[p][lane] <= '0;
          dout_reg[p][lane] <= '0;
        end
      end else if (chain_init) begin
        dout_valid[p] <= 1'b0;
        for (int lane = 0; lane < 4; lane++) begin
          my_val[p][lane] <= worst_entry(cfg_descending);
          dout_reg[p][lane] <= worst_entry(cfg_descending);
        end
      end else if (datapath_step) begin
        dout_valid[p] <= pe_input_valid[p];
        if (pe_input_valid[p]) begin
          for (int lane = 0; lane < 4; lane++) begin
            my_val[p][lane] <= pe_merged[p][lane];
            dout_reg[p][lane] <= pe_merged[p][lane+4];
          end
        end
      end
    end
  end

  always_ff @(posedge clk or negedge rst_n) begin : out_collect
    logic [WDMA_DATA_WIDTH-1:0] assembled;
    if (!rst_n || !topk_en || compute_start) begin
      direct_accum <= 0;
      direct_fill <= 0;
      direct_pending <= 0;
      direct_pending_last <= 0;
      direct_pending_data <= 0;
      second_waiting <= 0;
      second_active <= 0;
      second_count <= 0;
      second_pos <= 0;
    end else begin
      if (wdma_axis_tvalid && wdma_axis_tready) begin
        if (second_active) begin
          if (int'(second_pos) + WDMA_LANES >= int'(second_count)) begin
            second_active <= 1'b0;
            second_pos <= 0;
          end else second_pos <= 10'(unsigned'(int'(second_pos)+WDMA_LANES));
        end else begin
          direct_pending <= 1'b0;
          if (direct_pending_last && second_waiting) begin
            second_active <= 1'b1;
            second_waiting <= 1'b0;
            second_pos <= 0;
          end
        end
      end

      if (chain_init) begin
        direct_accum <= 0;
        direct_fill <= 0;
      end

      if (tap_fire) begin
        assembled = direct_accum;
        for (int lane = 0; lane < 4; lane++) begin
          if (lane < int'(tap_word_count)) begin
            assembled[(int'(direct_fill)+lane)*32 +: 32] = tap_first_word[lane];
            if (cfg_mode[1])
              second_buf[int'(tap_pe)*4+lane] <= tap_second_word[lane];
          end
        end
        if (int'(direct_fill) + int'(tap_word_count) >= WDMA_LANES ||
            tap_pe + 1 >= tap_pe_count) begin
          direct_pending_data <= assembled;
          direct_pending <= 1'b1;
          direct_pending_last <= tap_pe + 1 >= tap_pe_count;
          direct_accum <= 0;
          direct_fill <= 0;
        end else begin
          direct_accum <= assembled;
          direct_fill <= WDMA_FILL_BITS'(unsigned'(int'(direct_fill)+int'(tap_word_count)));
        end
        if (tap_pe + 1 >= tap_pe_count && cfg_mode[1]) begin
          second_waiting <= 1'b1;
          second_count <= round_k;
          second_pos <= 0;
        end
      end
    end
  end
endmodule
`default_nettype wire
