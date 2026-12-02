# TopK RTL

## 精简版 spec 对应的新实现

`topk.sv` 中的顶层模块 `topk` 对应
`D:/git_repo/npu8860_ai.wiki/ai_spec_test/topk.md`，使用该文档中的
`DW`、`TOTAL_NUM_WIDTH`、`CELL_SIZE`、`IN_WIDTH`、`K_PER_PASS`、
`CMP_MODE`、`MERGE_MODE` 参数和 `start`、22-bit 默认计数字段接口。
它与下文的旧版 `npu_topk_core` 是两个独立顶层；目前验证环境的
`rtl.f` 仍指向旧版文件，未自动切换。

新实现覆盖特殊浮点比较、拍内排序、比较矩阵、数据路由、脉动单元链、
多遍 `(value,index)` 门限筛选、三种输出模式和直通模式。输出值保留输入
的原始 32-bit 位型。模式 2 按整拍交替输出 index、value；只有 batch
结束时才对最后一拍的高位补零。计数使用 `TOTAL_NUM_WIDTH+1` 位，
可表示配置字段最大值加一。

当前实现按遍输入、波前读出，再进入下一遍；最后一遍读出期间不接收下一个
batch。因此目标功能数据流和输出顺序按 spec 实现，但尚未达到 spec 对跨 batch
读写重叠和稳态吞吐上界的要求。`CMP_MODE` 三个值都生成完整比较矩阵；
`MERGE_MODE` 三个值目前也没有实现文档要求的三种不同面积/时序拓扑。
拍内预排序以及总线拆分/拼接在顶层内实现，未例化文档列出的
`batcher_oddeven_merge`、`common_special_unpack`、`common_special_pack`
独立模块。新文件需要单独编译和验证，不应将其视为已经完成 PPA 收敛的版本。

当前环境未找到可调用的 SystemVerilog 仿真器或综合器；新实现尚未完成
编译、RTL 仿真或综合验证。
`rtl/tests/topk_spec_tb.sv` 提供一个两遍、同值、模式 2 和输出反压的独立
自检用例。有 Xrun 的环境可从仓库根目录运行：

```sh
xrun -sv rtl/topk.sv rtl/tests/topk_spec_tb.sv -top topk_spec_tb
```

## 旧版实现

顶层为 `npu_topk_core`，实现依据：

- `D:/git_repo/npu8860_ai.wiki/topk/topk_HL_spec.md`
- `D:/git_repo/npu8860_ai.wiki/topk/topk_LL_spec.md` v0.5

## 当前结构

```text
RDMA → narrow → sort4 L1/L2/L3 → 128级 PE chain
                                      ├─ threshold
                                      └─ streaming out_collect → WDMA
```

- entry 为 64 bit：原始 fp32 value + 32-bit index 字段；`idx[31]` 是 valid，
  `idx[30:0]` 是 batch 内原始位置。
- narrow 每拍最多产生 4 条 entry；最后一个输入 beat 的越界 lane 置 valid=0，
  不跨 round/batch 复用。
- sort4 是三级、5 个 compare-swap 的流水网络。
- 每个 PE 保存 4 条 entry，并寄存 bottom-4 后传；PE 内使用 4x4 rank merge。
- 取消旧版整 batch `4096x64` 结果缓存和单独 128 拍 DRAIN。
- PE 结果随波前依次定型：第一输出段直接打包，第二输出段使用
  `512x32` buffer。
- `maxmin_num_m1` 为 15 bit，支持 `K <= 32768`、最多 64 轮。

## 比较与 DEC-005

排序优先级固定为：

```text
valid（有效在前） → normalized fp32 value → batch-local index
```

- `eq_dat_insert_sel=0`：相等 value 按 index 升序；
- `eq_dat_insert_sel=1`：相等 value 按 index 降序；
- index 也相同时保持 compare-swap 左输入、PE my_val 侧在前；
- NaN 仅在比较时映射为同符号 infinity，denormal 映射为同符号 zero，
  ±0 相等；输出保留原始 fp32 位型。

多轮 threshold 保存完整 `(value,index)`，下一轮把排在门限之前或与门限
相同的条目置 valid=0，因此相等值不会跨轮重复或遗漏。

## 输出顺序

每轮 `K_r=min(512, K-512*r)`：

| out_mode | 第一段（波前直出） | 第二段（buffer 后读） |
|---|---|---|
| 0 | index | — |
| 1 | data | — |
| 2 | index | data |
| 3 | data | index |

每段独立按 WDMA beat 对齐，最后一拍未使用的高位 lane 填零。不同轮次按
round 顺序输出；上一轮第二段与下一轮第一段冲突时，上一轮优先。

## DMA 参数

默认 RDMA/WDMA 均为 256 bit。保留参数化接口以便复用：

```systemverilog
npu_topk_core #(.DMA_DATA_WIDTH(512)) u_topk (...);
npu_topk_core #(.RDMA_DATA_WIDTH(128), .WDMA_DATA_WIDTH(512)) u_topk (...);
```

当前实现要求 RDMA/WDMA 位宽均不小于 128 bit，且为 128 bit 的整数倍。
LL v0.5 的逐拍周期公式只对默认 256-bit 配置成立；其他位宽保持功能语义，
吞吐和输出拍数按各自 lane 数变化。

## 停顿与复位

- RDMA 缺少当前所需 beat 时，narrow/sort4/PE 和相位计数冻结；已经开始的
  第二输出段仍可继续排出。
- WDMA 有有效 beat 且 `tready=0` 时，全数据通路和收集指针冻结，输出保持。
- `topk_en=0` 丢弃未完成 job 回到 IDLE。
- busy 期间再次给 `compute_start`，立即丢弃旧状态并锁存新配置。

## 检查与剩余工作

`rtl/tests/npu_topk_core_tb.sv` 是独立自检 testbench；输入按每个 round 的
完整 RDMA beat padding，oracle 使用 DEC-005 全序并按 round 生成输出段。

```sh
vcs -full64 -sverilog rtl/npu_topk_core.sv rtl/tests/npu_topk_core_tb.sv \
  -top npu_topk_core_tb -o /tmp/topk_rtl_simv
/tmp/topk_rtl_simv
```

当前 Windows 环境完成了 SystemVerilog 语法/参数展开和 Python 模型单测，
未运行 VCS/Xrun RTL 仿真，也未执行 DC/Genus 综合与 STA。`512x32` 第二段
buffer 的寄存器/SRAM 实现以及动态 PE tap mux 仍需要综合、时序和 PPA 评估。
