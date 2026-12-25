# W2：让判定能解释、能复现、机器能读（2026-12-25）

本阶段只改善 **v0.1 alpha 的易用性与证据可读性**，不增加判定种类、不扩大“只验单页 JLCEDA 网表”的承诺，也没有新的 EDA 写入。示例复用 W1 的真实快照与契约夹具；12 V 与 `[3.6, 4.4] V` 是测试输入，不是电源实测值或器件规格。

## 1. 解决了什么

W1 结束时，`gbyz verify` 的 JSON 已含事实性的 targets/constraints/diff/summary，但调用者要自己从多条路径里拼出“先看哪条、缺了哪些证据”，Markdown 只能由调用方自己写；错误主要看 stderr，也没有把输入文件哈希与复现命令放进机器可读结果。W2 补的是证据链的**最后一公里**：

| 能力 | 实现（追加在旧结果之上；旧字段与退出码语义不变） |
|---|---|
| 判定解释 | JSON 新增 `diagnosis`（schema `gbyz.diagnosis.v0`）：`basis`、`headline`、`primary`、`violations_by_code`、`missing_by_side`、`next_checks`。 |
| Markdown 报告 | `gbyz verify --format md` 输出可直接阅读/保存的证据报告：判定、目标、约束代入、按路径的违例、缺失证据、下一步、输入 SHA-256 与复现命令。 |
| 来源与复现 | CLI 结果的 JSON 新增 `provenance`：工具版本 0.1.0a1；before/after/contract 的原路径、字节数、SHA-256；不含 `--out` 的 `reproduce.argv/command`。 |
| 结构化错误 | `verify --format json/md` 的契约/格式/文件/内部错误在 stdout 返回 `gbyz.error.v0`：`ok:false, exit_code:3, error.kind/message`，不再只靠 stderr；`--debug` 可保留 traceback 到 stderr 供定位。 |
| Python SDK | 导出 `build_diagnosis`、`build_provenance`、`render_markdown`；原有 `load_snapshot/normalize_netlist_response/load_contract/verify_snapshots` 保留。 |

核心判定函数仍只从结构化字段得出 PASS/FAIL/UNVERIFIED；`diagnosis` 是解释层，不参与放行，也不会把违例降级或把缺证变成 PASS。

## 2. 可直接复现的命令

在仓库根目录（已 `pip install -e .`）：

```powershell
# AC-01 真实改值：预期 PASS / 0
gbyz verify --before gate0/probes/netlist-v1-before.json `
  --after gate0/probes/reopen-netlist-v1-after.json `
  --contract examples/contracts/gate0-ac01.json --format md

# AC-02 真实误接线：预期 FAIL / 1（3 unexpected_change + 2 net_membership_changed）
gbyz verify --before gate0/w1_probes/v1-before.snapshot.json `
  --after gate0/w1_probes/w1-merge2-reopen.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md

# AC-04 真实 CLI 超时：预期 UNVERIFIED / 2（4 条 missing_evidence，0 违例）
gbyz verify --before gate0/w1_probes/v1-before.snapshot.json `
  --after gate0/w1_probes/w1-ac04-timeout.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md
```

`--format json` 的同一组命令可继续被脚本消费；`--out <file>` 仍写 UTF-8 文件。输入文件缺失时（例如传入不存在的契约）返回一行 JSON：

```json
{"error":{"kind":"contract","message":"无法读取契约 ..."},"exit_code":3,"ok":false,"schema":"gbyz.error.v0"}
```

## 3. 本次留存的可复核输出

以下文件均在 `gate0/evidence/`，由 0.1.0a1 对 W1 真实数据生成；`w2-manifest.json` 记录字节数与 SHA-256。

| 文件 | 用途 | 退出码 | SHA-256（前 16 位） |
|---|---|---:|---|
| `w2-ac01-result.json` | PASS 的机器可读结果（含 diagnosis/provenance） | 0 | `70F1BC68B6CD3B47…` |
| `w2-ac01-report.md` | PASS 的 Markdown 报告 | 0 | `DDDC966DA5B04DBF…` |
| `w2-ac02-diagnosis.json` | FAIL 的机器可读结果 | 1 | `261FB508926E6F57…` |
| `w2-ac02-report.md` | FAIL 的五条违例、路径与下一步 | 1 | `75D123E12CD35BE2…` |
| `w2-ac04-report.md` | UNVERIFIED 的四条缺证 | 2 | `CAABBB9FF83FD7B1…` |

真实 FAIL 报告把目标 PASS、约束 PASS 与 5 条违例并列显示，并给出逐条 `path`（如 `components.R1.pins.2.net`）和网络成员变化；真实 UNVERIFIED 报告只列缺证与需要补齐的变量，不列“无错误”作为通过依据。

确定性：对同一 AC-01 输入重复运行 `--format json` 与 `--format md` 各得到与上表 **字节相同** 的文件；W1 AC-06 的真实重复运行证据不变。

## 4. 边界（不要把 W2 说大）

- 没有新增真实 EDA 操作或新的硬件结论；真实数据仍来自 W1。W2 新增的是对这些数据的解释、渲染、来源记录与错误表示。
- `diagnosis.next_checks` 是针对已知错误码的**核对建议**，不是自动修复，也不替代 diff/missing_evidence 的逐条证据；`primary` 只是第一条违例，判定仍以全部结构化违反/缺证为准。
- “缺字段/错单位”等异常输入仍由合成单测覆盖；本阶段未把它改写成真实 EDA 响应。
- 尚未做：PCB/DRC、BOM 生成、多模型接入、MCP/Agent Skill 封装、视频与演示；不声称电路功能正确或可制造。
- 版本仍为 **0.1.0a1** 的 v0.1 alpha 工具；测试从 17 增至 22 个（新增诊断/来源/Markdown/错误四个方向的单测）。
