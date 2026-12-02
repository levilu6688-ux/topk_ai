# TopK testcase list

| Test | Status | Intent |
|---|---|---|
| `topk_smoke_test` | blocked on reviewed RTL/compare policy | Reset, K=8, N=16 basic data path |
| `topk_sort_direction_test` | planned | Ascending and descending results |
| `topk_special_fp_test` | planned | NaN, denormal, signed zero and infinity normalization |
| `topk_equal_value_test` | planned | DEC-005 index ascending/descending order |
| `topk_k_boundary_test` | planned | K=1/511/512/513/32767/32768 |
| `topk_multibatch_backpressure_test` | planned | Batch isolation, WDMA stalls and streaming output |
| `topk_illegal_cfg_test` | blocked on specified error behavior | N=0, K=0 and N<K |

No testcase may be promoted to implemented until its checker has a reviewed
expected-result contract and the regression collector reports a real engaged
comparison (`supported_seen > 0`).
