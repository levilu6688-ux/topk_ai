`ifndef TOPK_RDMA_STREAM_SEQ_SVH
`define TOPK_RDMA_STREAM_SEQ_SVH
class topk_rdma_stream_seq extends uvm_sequence #(topk_axis_beat);
  `uvm_object_utils(topk_rdma_stream_seq)
  bit [31:0] values[$];
  function new(string name = "topk_rdma_stream_seq"); super.new(name); endfunction
  task body();
    for (int unsigned base = 0; base < values.size(); base += 8) begin
      topk_axis_beat beat = topk_axis_beat::type_id::create($sformatf("beat_%0d", base/8));
      beat.data = '0;
      for (int unsigned lane = 0; lane < 8 && (base + lane) < values.size(); lane++)
        beat.data[lane*32 +: 32] = values[base + lane];
      start_item(beat);
      finish_item(beat);
    end
  endtask
endclass
`endif
