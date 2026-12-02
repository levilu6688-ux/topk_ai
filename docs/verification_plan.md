# TopK 验证计划

状态：待评审。本文是目标和检查方法，不代表这些检查已实现或通过。
八项审查要求对应：协议 §2、覆盖率 §3、验证点矩阵 §4、参考模型 §5 前半、
环境职责 §5 后半、用例 §6、目标/风险/完成标准 §1 与 §7、文档维护 §8。

## 1. 验证范围、目标、风险和完成标准

设计依据：`D:/git_repo/npu8860_ai.wiki/ai_spec_test/topk.md`，2026-10-28
10:56:29，SHA-256 `231973CCD17EB1260F9E8CE07DA9C566DC7D68B8A4505CEFEEECB909FD28F3E6`。
目标顶层为 spec 的 `topk`；默认参数为 `DW=256`、`TOTAL_NUM_WIDTH=22`、
`CELL_SIZE=4`、`IN_WIDTH=4`、`K_PER_PASS=512`。模块级验证只检查 TopK
的配置、RDMA/WDMA AXIS 与结果；DMA 地址和 byte mask 是单独的系统集成范围。

目标是证明合法输入下：按特殊浮点比较键和 batch 内原始 index 选出前 K；
多遍重读无重漏；输出方向、三种模式、拍内顺序、末拍补零、直通和反压正确；
连续 batch 不串扰。主要风险是跨遍同值门限、特殊值原始位型、最大计数、
最后一遍与下批重叠、双通道打包反压和 DMA 对齐/地址步进。

合法域为 `1 <= K <= N <= 2^TOTAL_NUM_WIDTH`、`out_mode in {0,1,2}`，
且例化参数满足 spec 约束。非空闲修改配置、缺少规定的 `start`、多遍输入
不一致及非法参数的 DUT 输出属于未定义行为，不作为功能 pass/fail 用例。

完成标准：

1. 固定并记录 spec、DUT、模型的版本/hash、参数、filelist 和仿真器版本；
   真 RTL 接线，proxy 结果不得算功能证据。
2. 第 4 节所有适用验证点都有实际 RTL 输出比较；每个测试
   `compared_jobs>0`、无额外/遗漏 beat、预期队列清空、无超时。
3. 冒烟、定向、随机、参数和长测全绿；无未解释的 mismatch、UVM error、
   SVA failure 或 `NO-COMPARE`。
4. 功能覆盖适用 bin 100%；代码/断言覆盖按第 3 节审查和豁免。
   P0/P1 缺陷关闭；未决 spec/DMA/性能项不得标记为已验证。

## 2. 协议与关键规则：如何检查、如何证明检查生效

| ID | 规则及来源 | 检查方法 | 检查生效的证据 |
|---|---|---|---|
| P01 | RDMA stall 时 valid/data 稳定；接口 | RDMA SVA，monitor 只采握手 | 长背压命中前提；checker 单测故意改 data 后必须失败 |
| P02 | WDMA stall 时 valid/data 稳定；接口 | WDMA SVA，逐拍稳定性监测 | ready 抖动/长低命中；故意违例必须失败 |
| P03 | 异步低有效复位；接口/状态 | reset SVA、复位后重新比较 | 空闲、输入、输出、stall 时复位；旧 job 不泄漏 |
| P04 | start 单拍、合法配置、工作时稳定；配置约束 | 控制 SVA、driver 约束 | start/stability 前提命中；checker 负向单测报警 |
| P05 | 低位先到；每遍 `ceil(N/L)` 个输入 beat，`L=DW/32` | RDMA monitor 按握手分帧、重建 index | N=1、L-1、L、L+1；与激励清单逐位比对 |
| P06 | 同 batch 重读 `P=ceil(K/K_PER_PASS)` 遍 | monitor 对各遍有效 N 项逐位比较 | K=K_PER_PASS±1、P≥3；checker 负测不作为 DUT 结果判据 |
| P07 | 输出拍数：模式 0/1 为 `ceil(K/L)`，模式 2 为两倍 | scoreboard 计数、比对、额外 beat 检测 | 三模式和末拍不满均有非零比较 |
| P08 | 模式 2 每组先 index beat 后 value beat | 逐 beat oracle，batch/group/channel 分帧 | 多组、跨遍、末组、背压 |
| P09 | bypass 逐位直通 | 输入/输出握手队列比较 | 任意 payload 与双向 stall |
| P10 | 阵列 valid、同值 index、was_retained | 仿真期矩阵断言 + 端口结果 oracle | 全同值跨 beat/Cell/pass；断言触发和故障注入 |
| P11 | data/index 双通道反压不死锁；附录反压 | 分别阻塞两通道，计数与超时 | 恢复后结果完整，内部断言前提命中 |

现有 P01/P02 有基本 SVA；其他检查需要实现或审查。现有控制 SVA 把
`start` 限定为 `topk_en=1`，且在 `topk_en=1` 的空闲期仍要求配置稳定，
两者都必须先按新版 spec 的合法场景复审，不能直接计入 P04。断言编译、bind 成功、
前提被真实 RTL 激发、故意违规能报错，四者缺一不可。proxy 空跑或断言
零触发不能算检查有效。故障注入仅用于 checker 自检。

## 3. 覆盖率：采样时点、目标与未覆盖处理

| 类型 | 采样时点与范围 | 目标 |
|---|---|---|
| 功能 | start 接受时采配置；RDMA/WDMA 每次握手采流量；oracle 完成比较才记“已验证 job” | 合法适用 bin 100%，报告命中数及通过比较数 |
| 配置/交叉 | sort_type×out_mode×eq；K/N 边界、pass 数、batch 数、参数组 | 三维合法交叉全覆盖；高维交叉只定义风险组合 |
| 数据 | 仅采 N 个有效 lane；符号、±0/Inf/subnormal/NaN payload、归一化相等、跨界重复 | 每类及关键交叉至少一个定向测试 |
| 流控 | RDMA bubble，WDMA stall 长度 0/1/2–7/≥8，末拍和 index/value 边界 stall | 各类有握手与恢复事件 |
| 断言 | antecedent 次数、cover property、checker 负测结果 | 每条关键断言非零触发，负测可检出 |
| RTL 代码 | 只统计目标 DUT，不含 proxy、UVM、模型；参数 elaboration 分开统计 | FSM 状态/转移 100%；line/branch ≥95%；condition/toggle ≥90% |

未覆盖项分为激励缺失、检查未接入、合法但不可达、spec 待决、工具限制。
前两类补齐；不可达项需 RTL/验证双人复核并留证；待决项不能靠降低目标
或静默 exclude 结案。功能覆盖必须与 `compared_jobs` 同报，防止只发送
激励而没有检查结果。

## 4. 验证点矩阵：来源、检查、覆盖目标和用例

`S` 指该 spec 中的章节及行号；`Txx` 指第 6 节。ID 固定，不复用。

| ID | 来源 | 要验证的内容和场景 | 主要检查/覆盖目标 | 用例 |
|---|---|---|---|---|
| V01 | S 12–53 | start、合法配置、enable/bypass | 两种 enable，复位后首次 start；控制 SVA/直通比对 | T01,T09,T11 |
| V02 | S 55–58 | 输入低位优先和末 beat 垃圾 lane | N mod L=0/1/L-1；输入重建/index | T01,T04 |
| V03 | S 60–65 | ±NaN/Inf/zero/subnormal 的比较键 | 全部类别及符号、归一化相等；bit-key oracle | T03,T05 |
| V04 | S 65 | eq=0/1，按原始全局 index 排位 | 跨 lane/beat/Cell/pass；完整 `(key,index)` 比较 | T03,T06 |
| V05 | S 52–58 | 升/降序，K=1、K=N | 两方向×两端点；顺序、集合、数量 | T02,T04 |
| V06 | S 58、203 | P>1，阈值过滤无重漏 | K_PER_PASS-1/等于/+1，P≥3 | T06,T07 |
| V07 | S 67–73 | 三种输出模式、低位优先 | 模式×末拍高位零；逐 beat 比较 | T02,T04,T08 |
| V08 | S 69–73 | 模式 2 idx/value 成对交错 | 跨 pass/batch 边界配对、总拍数 | T08,T10 |
| V09 | S 73、210 | 仅 batch 末尾补零，两个逻辑通道打包 | K mod L=0/1/L-1；尾部零与额外 beat | T04,T08 |
| V10 | S 209、247 | 末遍读取与下 batch 输入重叠 | B≥2、短/长 N、背压；batch 隔离 | T10,T12 |
| V11 | S 213–221 | 比较矩阵、路由、valid/was_retained | 合法 CMP×MERGE 9 组合；内部断言和端口 oracle | T13 |
| V12 | S 247–248 | 输入空泡和输出反压 | 双向单独/同时 stall，稳定性和无死锁 | T09,T12 |
| V13 | S 250–277 | 单微拍一遍、多遍等待阈值、连续 batch | 每条合法 FSM 转移；结果和进度 | T01,T07,T10 |
| V14 | S 11、251 | 复位与重新 start | 空闲/输入/输出/背压；旧数据不串入新 job | T11 |
| V15 | S 28–47 | 参数和最大计数变化 | DW=128/256/512、代表 IN/CELL/K；结果及拍数 | T13,T14 |
| V16 | S 75–107 | DMA 每遍行对齐和重复读取 | P=1/>1、N 对齐/不对齐；内存→AXIS | T15 |
| V17 | S 109–160 | WDMA byte mask 与模式 2 双张量地址 | K 对齐/不对齐、B>1；AXIS→内存逐字节 | T15 |
| V18 | S 243–244 | 稳态 batch 周期 | 无气泡/无反压；公式定稿后判定 | T16，待 D-03 |
| V19 | S 60–73、209 | 特殊值数值输出原始 32-bit 位型 | NaN payload、subnormal、-0 逐位比对 | T05，待 D-01 |

V16/V17 是 DMA 系统级验证点；没有真实 DMA 时模块级只能检验等价
AXIS 序列，不能宣称 DMA 配置已验证。

## 5. 参考模型接入、比较方式和环境结构

以 `refmodel/topk_model.py` 为离线语义 oracle：输入为每 batch 的原始
32-bit 数组、N/K、方向、eq、模式和参数；输出为按 batch/group/channel
标识的预期 `DW` 位 beat。比较键将 NaN 映射同符号 Inf、subnormal 映射
同符号 0、±0 视作相等，再以原始 batch index 决胜。oracle 对每 batch
的 N 个逻辑元素排序一次；另由输入 monitor 核对接口的 P 遍重读。
数值输出暂按原始位型，D-01 确认前不签收 V19。

建议接入路径：回归脚本由 seed 生成配置、stimulus 与 expected-beat 文件；
UVM sequence 读 stimulus，scoreboard 独立读 expected。输入 monitor 只依据
**已握手** beat 重建每遍并核对清单；输出 monitor 每次握手后按
`batch/group/channel/lane` 逐 bit 比较，检查补零、总数、额外 beat、
残留和超时。bypass 用原始输入 beat 队列比较。模型自身以手算小例、
独立 bit-key 实现和随机全排序交叉检查；记录版本/hash 及不支持的范围。

现状不能直接接入：Python 模型仍限制 `K<=32768`、接受模式 3，且按旧版
每遍分段打包；UVM scoreboard 仅支持 `K<=512` 且 K/N 为 8 的倍数，
模式 2 按整批 index 后整批 value 比较。新版要求模式 2 每组交错、仅
batch 末尾补零。模型/scoreboard 未迁移时结果必须标为 `UNSUPPORTED`
或 `NO-COMPARE`，不得 PASS。

当前 `rtl/topk.sv` 的说明还明确指出未实现“末遍输出与下 batch 输入重叠”，
且 CMP/MERGE 模式未形成 spec 要求的不同优化拓扑；V10 和 V18 不能因
该候选 RTL 的其他功能用例通过而自动关闭，V11 需分别验证功能与实现结构。

```text
test / virtual sequence
  ├─ ctrl agent ── ctrl_if ─┐
  ├─ RDMA agent ── rdma_if ┼─ DUT harness ── topk RTL
  └─ WDMA sink ── wdma_if ┘       │
       ├─ monitors → scoreboard ← oracle expected beats
       ├─ monitors → coverage collector
       └─ interfaces/core → bound SVA and internal checkers
```

`tb_top` 创建 clock/reset、接口和 harness；`dut_select`/wrapper 唯一负责
DUT 端口映射；driver 只驱动 pin，monitor 只采握手，scoreboard 比较，
coverage 按事件采样，bind SVA 查协议。构建顺序：接口→公共 package→
UVC→env/test→DUT wrapper→SVA/bind→top；proxy 只用于编译检查。

迁移准入：将 `topk_tb_pkg`、ctrl 接口/agent、wrapper、filelist、SVA、
scoreboard、coverage 从旧版 15/21 位、`compute_start`、模式 3 改为
spec 的 22/22 位、`start`、模式 0–2，重新审查 DW 参数化。

## 6. 用例清单：内容、场景、检查和运行

以下均为目标用例；当前仅有旧版 `topk_smoke_test`，需迁移复审。
每个测试须启用 scoreboard、握手计数和超时，并报告命中的 V/P ID。

| ID / 建议名称 | 场景和要验证的内容 | 检查方式 | 运行 |
|---|---|---|---|
| T01 `topk_spec_smoke_test` | reset/start；N=16 K=8 单 batch | 值/index、拍数、控制 SVA | 每次提交 |
| T02 `topk_direction_mode_test` | 同一输入升/降序，模式 0/1 | 完整结果逐 beat 比较 | 定向 |
| T03 `topk_tie_test` | 全同值、跨 lane/beat/Cell、eq 0/1 | 原始 index 全序、矩阵断言 | 定向 |
| T04 `topk_size_boundary_test` | N=1/L±1；K=1/L±1/K_PER_PASS±1/N | 垃圾 lane、补零、拍数 | 定向 |
| T05 `topk_fp_special_test` | ±0、±subnormal、±Inf、不同 payload 的 ±NaN | 比较键、eq、raw 位型待 D-01 | 定向 |
| T06 `topk_threshold_tie_test` | 大量值等于第 K_PER_PASS 名；K=K_PER_PASS+1 | 跨遍无重漏、index 顺序 | 定向 |
| T07 `topk_multipass_test` | P=2/3/更大，每遍重读相同 N 项 | 输入逐遍校验、跨遍排序 | 夜间 |
| T08 `topk_mode2_pack_test` | 模式 2，多组/跨 pass，K 对齐与不对齐 | idx/value 成对、末拍各自补零 | 定向 |
| T09 `topk_bypass_flow_test` | bypass 任意 payload，双向反压 | 逐 bit 直通、AXIS SVA | 每次提交 |
| T10 `topk_multibatch_test` | B=2/3，连续输入和末遍重叠 | batch 隔离、index 从零重启 | 夜间 |
| T11 `topk_reset_restart_test` | 空闲/输入/输出阻塞时复位 | 旧结果清除、重新 job | 定向；细节待 D-05 |
| T12 `topk_backpressure_test` | RDMA bubble、WDMA 长停顿、交替停顿 | 无死锁/丢拍，SVA、超时 | 随机/夜间 |
| T13 `topk_impl_modes_test` | CMP×MERGE 9 个合法组合，小规模数据 | 参数编译、结果等价、矩阵断言 | 参数构建 |
| T14 `topk_param_width_test` | DW=128/256/512，代表 IN/CELL/K，最大 N/K | 位宽、拍数、结果 | 参数/长测 |
| T15 `topk_dma_integration_test` | P=1/>1，模式 0/1/2，padding/stride | DMA 内存镜像与 AXIS 对照 | 系统级；待 D-02 |
| T16 `topk_throughput_test` | 无气泡无反压，连续多 batch | 首拍/末拍时间戳，公式待定 | 性能签收 |
| T17 `topk_random_regression_test` | 约束随机合法配置和值，固定 seed | oracle、SVA、覆盖、超时 | 夜间，多 seed |

顺序：模型单测和 checker 故障注入→结构检查/proxy 编译→新版 RTL
编译→smoke→定向→随机/参数/长测→DMA/性能。现有入口为
`make -C verif/regress run DUT=1 TEST=<name> SEED=<seed>` 与
`make -C verif/regress regress DUT=1 HARNESS_CASELIST=<file> HARNESS_SEED=<seed>`；目标用例
尚未加入 caselist。失败以原 seed、spec/DUT/model hash 复现。缺少仿真器、
RTL 未接线或用例未实现时记 `NOT-RUN`，不能写 PASS。

## 7. 待决规则与分阶段签收

| 决策 ID | 待确认事项 | 影响和暂行处理 |
|---|---|---|
| D-01 | 特殊值输出是否明文保留原始 32-bit 位型 | V19/T05 暂按“仅比较时转换”理解；签收前需明确 |
| D-02 | DMA 行首低位对齐、行末补齐、WDMA byte mask、负 stride/地址增量 | V16/V17 只能先做理想 AXIS，系统级不签收 |
| D-03 | 吞吐公式中的 `t_pre`、`C`、out_mode/DW 影响与不等号方向 | V18 只记录实测周期，不判性能 PASS |
| D-04 | start 接受时点、配置锁存、忙闲判断、直通首次 start | P04/V01 暂只驱动保守合法序列 |
| D-05 | 复位中断 job 后清空的精确周期边界 | P03/V14 暂检验旧数据不进入新 job |
| D-06 | 边读边写 credit 是否包含 unpack/预排序在途数据；同拍读清写优先级 | V10/V11 功能结果照常比，微架构时序另签 |

G0：spec/决策评审；G1：DUT 接线、模型、scoreboard 和 checker 自检；
G2：smoke/定向全绿；G3：随机、参数、长测及覆盖闭合；G4：DMA 集成和
性能签收。G2 不能代替 G3/G4；待决项仅能在明确的阶段范围内暂缓。

## 8. 文档维护、评审与重要决定记录

验证负责人维护本计划。每次 spec 更新先核对路径、时间和 SHA-256，形成
“需求差异→受影响 V/P/T ID→模型/激励/checker/coverage 修改→回归证据”
的变更记录。新增验证点分配新 ID；删除或放宽检查须记原因、影响、替代
检查及 RTL/验证负责人评审结论。D-01–D-06 的决策记录需包含提出人、
批准人、日期、依据和复核回归批次。

每次回归归档 spec/DUT/model 版本或 hash、参数、仿真器版本、命令/seed、
caselist、逐用例 `run.log`/`command.json`、`batch.json`、`report.json`、
`report.md`、`failed.caselist`、覆盖数据库/waiver、断言触发数、
scoreboard 比较数和缺陷链接。现有 `verif/regress` 只生成其中部分文件；
覆盖和完整版本信息需扩展收集。最终评审逐项核对第 1 节退出标准与遗留风险。
