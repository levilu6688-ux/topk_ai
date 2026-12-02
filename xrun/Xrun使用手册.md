# Xrun Wrapper 使用手册

## 1. 文档依据

本文综合以下两类资料：

- `skills/Xrun Tool-v37-20260707_161934.pdf`：说明 Xrun wrapper 的使用意图和常用流程。
- `npu8860_ai/xrun/` 仓库内当前源码：确认命令行参数、TDL 字段、编译/仿真阶段和输出目录的实际实现。

当两者描述不一致或 PDF 未展开细节时，以当前 wrapper 源码说明“脚本实际如何转交参数”；VCS、Verdi、URG 等底层工具选项仍以对应工具文档为准。

## 2. 总体流程

```text
xrun.py
  -> TdlManager.py  解析/继承/筛选 TDL，按 database 分组
  -> VcsWrap.py     调度一个或多个 database 编译
     -> VcsFlow.py  生成 filelist、编译并展开 simv
  -> SimWrap.py     调度一个或多个 testcase
     -> SimFlow.py  运行 simv，分析 PASS/FAIL，按需重跑
  -> ReadReport.py  汇总报告
  -> Coverage.py    按需合并覆盖率
```

常用环境变量：

- `TEST_DIR`：TDL 默认目录。
- `FILELIST_DIR`：filelist 默认目录，未指定 `-f` 时使用 `asic.f`。
- `OUTPUT_DIR`：compile、sim、coverage 和 Report 的输出根目录。
- `TOOLS_HOME`：wrapper 脚本目录。

常见 alias 中，`xr` 通常等价于 `python3 $TOOLS_HOME/xrun.py`。

## 3. TDL 的阶段归属

| TDL 字段 | 最终用途 | 阶段 |
| --- | --- | --- |
| `+vhdl_opts` | 追加到 `vhdlan` | 编译 |
| `+vlog_opts` | 追加到 `vlogan` | 编译 |
| `+vcs_opts` | 追加到 `vcs` elaboration | 编译/展开 |
| `+fdef` | 交给 `GenFilelist.py` 做 filelist 条件展开 | filelist 生成 |
| `+pre_comp` / `+pos_comp` | 编译前/后命令 | 编译 |
| `+sim_opts` | 追加到生成的 `simv` 命令 | 仿真 |
| `+pre_sim` / `+pos_sim` | 仿真前/后命令 | 仿真 |
| `+data_base` | 决定共享编译数据库 | 分组/路径 |
| `+seed` | 生成 `+ntb_random_seed=<seed>` | 仿真 |
| `+rt` | testcase 展开次数 | 回归展开 |

继承规则由 `extends` 控制。指定部分 TDL 文件时，必须同时加载其父 template 所在文件。例如子 case 继承 `base.tdl` 的 `unpack_base` 时，不能只传子 TDL。

## 4. 命令行参数与 TDL 的对应关系

| 命令行 | 作用 |
| --- | --- |
| `-t <tdl...>` | 只加载指定 TDL 文件 |
| `-ext <tdl...>` | 排除指定 TDL 文件 |
| `-n <case...>` | 选择一个或多个 testcase |
| `-ln` | 列出展开后的 testcase，并生成 `test_name_list` |
| `-rt <n>` | 覆盖 TDL 中的 `+rt` |
| `-s <seed>` | 指定 seed |
| `-ls` | 未显式指定 `-s` 时复用上次 seed |
| `-vho <args...>` | 追加 `vhdl_opts` |
| `-vlo <args...>` | 追加 `vlog_opts` |
| `-vco <args...>` | 追加 `vcs_opts`，属于编译/展开阶段 |
| `-sio <args...>` | 追加 `sim_opts`，属于 simv 运行阶段 |
| `-fd <defs...>` | 追加 filelist 条件 define，不等同于 SV `+define+` |
| `-td <defs...>` | 供 TDL 的 `` `ifdef/`ifndef`` 展开使用 |
| `-f <filelist...>` | 指定编译 filelist |
| `-fo` | 只生成 filelist/compile 入口，不运行编译和仿真 |
| `-so` | simulation only；已有 `simv` 时跳过普通编译 |
| `-ns` | compile only，不启动仿真 |
| `-c` | 删除当前 database 的 compile 目录后重编 |
| `-cs` | 删除当前 testcase 的 sim 目录后重跑 |
| `-w` | 单 case 时增加 `+FSDB` |
| `-wf` | 多 case 时也强制全部 dump 波形 |
| `-st/-et` | 添加 `+FSDBSTARTTIME/+FSDBSTOPTIME` |
| `-re` | 单次失败后按 wrapper 流程重跑 |
| `-rf` | 根据已有报告重跑失败 case |
| `-al` | 只分析已有日志 |
| `-cov <name>` | 开启覆盖率并指定 coverage 任务名 |
| `--cov-post-script <path>` | coverage merge 成功后执行反标脚本；脚本失败会让流程返回失败 |
| `--cov-post-log-root <path>` | 将回归 `simv.log` 根目录作为 `--log-root` 传给反标脚本 |
| `-ncm` | 不自动 merge coverage |
| `-p <n>` | 最大并行度 |
| `-q/-m/-r` | LSF queue、host、memory 配置；queue 默认使用 `normal` |
| `-lb` | 不使用 LSF wrapper |
| `-d <db...>` | 只运行指定 database |
| `-o <dir>` | 修改 database 输出根目录的子路径 |
| `-sd <dir>` | 修改默认 `sim` 子目录名 |

使用 `nargs='+'` 的参数会持续收集后续 token，直到遇到下一个 wrapper 选项。传复杂底层参数时应注意 shell 引号和参数边界。

## 5. 三种 define 不要混用

### 5.1 TDL 条件 define：`-td`

用于控制 TDL 文本中的条件块：

```csh
xr -td "UNPACK_COV=1" -n test_unpack_smoke
```

它不会自动成为 SystemVerilog 编译宏。只有条件块内部显式写入 `+vlog_opts +define+...`，SV 才能看到该宏。

### 5.2 Filelist 条件 define：`-fd` / `+fdef`

由 `GenFilelist.py` 使用，主要控制 filelist 内容选择。不要把它直接解释为 `vlogan +define+`。

### 5.3 SystemVerilog 编译宏：`+define+...`

必须进入编译路径，通常放在 TDL 的 `+vlog_opts`，或用经确认会转交给 `vlogan` 的命令行入口。它不能通过 `-sio` 在运行期切换。

同一 `data_base` 下的 testcase 必须具有一致的编译参数；wrapper 会检查 `vhdl_opts/vlog_opts/vcs_opts/pre_comp/pos_comp`。因此参数化回归应为每种编译配置建立独立 database，例如：

```tdl
+data_base common_special_unpack_dw256
+vlog_opts +define+UNPACK_DATA_WIDTH=256
```

再对每个 database 运行同一组 testcase。改变编译宏后不要复用旧 `simv`。

## 6. 常用命令

```csh
# 查看所有 testcase
xr -ln

# 单 case
xr -n test_unpack_smoke

# 固定 seed
xr -n test_unpack_smoke -s 12345

# 同一 case 多 seed
xr -n test_unpack_random -rt 20

# 多个 case
xr -n test_unpack_smoke test_unpack_random test_unpack_stress

# 指定 TDL；子 TDL 与父 template 一起加载
xr -t base.tdl directed.tdl -n test_unpack_partial_transfer

# 波形
xr -n test_unpack_smoke -w

xr -n test_unpack_smoke -w -st 100 -et 1000

# 仿真 plusarg
xr -n test_unpack_smoke -sio +TRACE_CYCLE +TRACE_FULL_DATA

# 清理该 case 的 sim 目录后重跑
xr -n test_unpack_smoke -cs

# 清理 compile 数据库并完整重编
xr -n test_unpack_smoke -c

# 只编译 / 只仿真
xr -n test_unpack_smoke -ns
xr -n test_unpack_smoke -so

# 覆盖率
xr -td "UNPACK_COV=1" -cov common_special_unpack_cov -n test_unpack_random -rt 20

# 覆盖率 merge 成功后自动反标；脚本由当前 Python 解释器执行并自动追加 --write
xr -td "UNPACK_COV=1" -cov common_special_unpack_cov \
  --cov-post-script scripts/backannotate_coverage.py \
  --cov-post-log-root "$OUTPUT_DIR/common_special_unpack/sim"
```

## 7. 波形、日志和覆盖率

- `SimFlow.py` 始终生成 `simv.log`。
- `-w`/`-wf` 最终通过 `+FSDB` 控制波形；单 case 的 sim 目录内会生成相应波形文件。
- `-st/-et` 只是把时间 plusarg 传入仿真，testbench/dump 逻辑必须支持它们。
- `-cov <name>` 会让编译和仿真使用同一个 coverage 根目录；代码覆盖率类型由 wrapper 当前实现固定为 `line+cond+fsm+tgl+branch+assert`。
- 只有回归没有失败时才适合自动 merge；调试阶段可使用 `-ncm` 保留各 case 数据库。
- `--cov-post-script` 只会在全部 case PASS 且 URG merge 返回成功后执行。URG 返回后，wrapper 最多等待 120 秒，直到报告入口和所有 group 页面出现且连续两次检查保持稳定；随后调用 `python <script> --coverage-dir <coverage_dir> --write`。指定 `--cov-post-log-root` 时还会追加 `--log-root <path>`。
- 反标脚本不存在、返回非零、单独使用 `--cov-post-log-root`，或者将 `--cov-post-script` 与 `-ncm` 同时使用时，Xrun 返回失败，避免回归 PASS 但 Excel 未更新。

典型目录结构：

```text
$OUTPUT_DIR/<data_base>/compile/
$OUTPUT_DIR/<data_base>/sim/<testcase>/
$OUTPUT_DIR/coverage/<coverage_name>/
$OUTPUT_DIR/<...>/Report/
```

实际项目可通过 `-o` 和 `-sd` 改写其中的 database/sim 子路径。

## 8. 清理与 status 文件

- `-c` 触发 `VcsFlow.CleanForder()`，删除当前 `comp_dir`。
- `-cs` 触发 `SimFlow.CleanForder()`，删除当前 `sim_dir`。
- 编译开始前，`VcsFlow.StatusCheck()` 删除旧的 `compile/status`；编译结束后 `FinialStatus()` 写入新的 `PASS` 或 `FAIL`。
- `VcsWrap` 等待 status 文件出现后汇总编译结果。启动前删除旧 status 可以避免父进程误把上一次结果当成本次结果。

清理参数会递归删除 wrapper 展开出的目录。使用前应先通过 TDL 展开结果、日志或 `test_tdl.json` 确认 `comp_dir/sim_dir` 正确。

## 9. 排查顺序

1. `xr -ln`：确认 TDL 被加载、case 名正确。
2. 检查父 template 是否和子 TDL 一起加载。
3. 检查 `tm_out_tdl_dicts.json`/`test_tdl.json`：确认 database、compile/sim opts 和输出路径。
4. 检查 `compile/filelist.f`、`vlogan.log`、`vcs.log`。
5. 检查 testcase 目录内的 `simv.log`。
6. 编译参数变化时使用新 database，或明确使用 `-c` 重编。
7. 仿真 plusarg 变化通常可 `-so` 复用同一个 `simv`；SV 编译宏变化不能。
8. 多 case/多 database 异常时，先缩小为单 database、单 case、固定 seed。

## 10. 当前实现注意项

- 源码中部分方法名保留历史拼写，例如 `CleanForder`、`FinialStatus`，调用处需保持一致。
- `-fo` 的帮助文字较简略；当前 `VcsFlow` 在生成 filelist/compile makefile 后退出，不执行正常 compile/sim。
- `-ncm` 的 argparse help 文字与实际变量名不一致；其真实用途应结合 `Coverage.py` 判断为禁止自动 merge。
- wrapper 负责参数转交，不保证任意底层 option 组合都合法。新增 VCS/Verdi/URG 参数时仍需查对应工具文档。
