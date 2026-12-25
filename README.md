# 改必有证

**嘉立创 EDA 工程变更验收 CLI/SDK**

> 先立契约 · 独立取证 · 可复算判定

参赛：嘉立创 EDA AI 驱动硬件开发工具生态热身赛 · 工具生态赛道

`#嘉立创EDA AI生态热身赛`

公开 GitHub 仓库：<https://github.com/xiaohaili357-png/gai-bi-you-zheng>

许可证：[Apache License 2.0](LICENSE)（版权归项目作者所有；见 [`LICENSE`](LICENSE)）。

## 当前状态（2026-12-25 W11 提交前最终复验，v0.1.0a5）

- **W12 可选模型只读复核（工作区原型，不改版本、核心判定或 `src/`）**：新增独立脚本与 5 个测试，模型只复述真实 `gbyz verify` 字段，本地校验器拒绝篡改判定/计数或增删字段；`compact --case-id` 支持逐请求串行。工作区全量 **54 个 unittest OK（4.569 s）**。`kimi-kpro / kimi-k3.1-pro` 的一份已保存响应经确定性校验 **4/4 匹配**，但该次子代理同时报 `429`，所以只证明这份响应内容匹配，**不宣称调用稳定完成、厂商认证或多厂商兼容**；其他厂商未调用。详见 [`W12 模型复核记录`](docs/w12-model-review-2026-12-25.md)。这是 W12 工作区状态，下方 W11 的 49 个测试属于原干净克隆基线。
- **W11 提交前最终复验**：从公开 GitHub 的 `6d7dd3e` 干净克隆后，按 README 可编辑安装并实测 **49 个 unittest OK（3.301 s）、验收矩阵 14/14、`run_demo.py` exit 0、MCP smoke exit 0**，`gbyz --version = 0.1.0a5`，验证后克隆工作区仍干净。官方提交要求逐项对照见 [`提交前验收清单`](SUBMISSION_CHECKLIST.md)、[`w11-cleanclone.json`](gate0/evidence/w11-cleanclone.json) 与 [`w11-cleanclone.txt`](gate0/evidence/w11-cleanclone.txt)。W11 只补复验证据与清单，不改代码或判定，官方页面最终提交仍由本人操作。
- **W10 契约算术边界（v0.1.0a5，修复异常归类）**：合法算术表达式在运行期得到**非实数**时（例如 `vin ** 0.5` 配 `vin="-1 V"`，Python 返回复数），旧 a4 的 CLI 把 `TypeError: must be real number, not complex` 包装成 `error.kind=internal`；现在明确判为**约束求值缺证 → UNVERIFIED / 2、missing_evidence=1、violations=0**，不再标成内部错误。同一分式乘方在非负底数（`vin="4 V"`）仍正确算出 `2 V` 并 **PASS / 0**。新增 3 个测试，当前 **49 个 unittest 通过**。见 [`W10 契约算术边界记录`](docs/w10-arithmetic-boundary-2026-12-25.md)、[`w10-nonreal-power.json`](gate0/evidence/w10-nonreal-power.json)、[`w10-valid-fractional-power.json`](gate0/evidence/w10-valid-fractional-power.json) 与 [`w10-manifest.json`](gate0/evidence/w10-manifest.json)。
- **W9 可执行验收矩阵（v0.1.0a4，核心判定未改）**：新增 [`examples/acceptance-matrix.v1.json`](examples/acceptance-matrix.v1.json) 与 [`examples/run_acceptance_matrix.py`](examples/run_acceptance_matrix.py)，一条命令 `python examples/run_acceptance_matrix.py` 就调用真实 `gbyz verify` CLI 复跑 **14 个用例**：PASS 3、FAIL 3、UNVERIFIED 2、ERROR 6，实际 `MATRIX OK: 14/14 passed; 0 mismatch`。覆盖 W4 真实改值/误接线/多余导线、W5 真实错单位与缺目标字段、W1 超时旧快照、W8 契约护栏和缺失契约输入错误。新增 3 个测试，当时 **46 个 unittest 通过**；W10 后仍 14/14 全过。见 [`W9 验收矩阵记录`](docs/w9-acceptance-matrix-2026-12-25.md)、[`w9-acceptance-matrix.txt`](gate0/evidence/w9-acceptance-matrix.txt) 与 [`w9-manifest.json`](gate0/evidence/w9-manifest.json)。
- **W8 契约护栏收紧（v0.1.0a4）**：契约顶层、target、constraint 的**未知字段不再静默忽略**（例如 `constrains`、`ref_typo`、`range_typo`）；`constraints` 必须显式存在（没有约束也须写 `[]`）；`description` 必须是字符串。这类输入现在是结构化 **ERROR / 3**（`error.kind=contract`，没有 verdict），不再可能因拼写错误悄悄少跑约束而被判 PASS。真实 W4 快照的 PASS/0 与 FAIL/1（12 条违例）回归不变；新增 4 个测试（当时 **43 个 unittest 通过**）。见 [`W8 契约护栏记录`](docs/w8-contract-guard-2026-12-25.md) 与 [`w8-manifest.json`](gate0/evidence/w8-manifest.json)。
- **W7 最终演示刷新（v0.1.0a3，判定未改；W8 未重录视频）**：旧的 `gbyz-w3-demo.mp4` 是 a2 回放，AC-02 当时只显示 5 条违例；现新增由真实子进程重新采集的 [`w7-demo-transcript.txt`](gate0/evidence/w7-demo-transcript.txt) 与 [`gbyz-v0.1.0a3-demo.mp4`](demo/gbyz-v0.1.0a3-demo.mp4)（1280×720、15 fps、32.73 s、669,902 B，**真实输出回放，非实时录屏**）。AC-02 的 12 条违例在同一 transcript 中分 ①/② 两屏完整展示；W7 当时 39 个 unittest 全过。旧 a2 视频原样保留作历史。W7 是最后一次录制回放，视频标签仍为录制时版本 a3。见 [`W7 最终演示记录`](docs/w7-final-demo-2026-12-25.md) 与 [`demo/README.md`](demo/README.md)。
- **W6 公开交付验收**：补齐 Apache-2.0 [LICENSE](LICENSE) 与包许可证元数据，新增带统一话题的 [`demo/README.md`](demo/README.md) 视频说明。从公开提交 `e40371c` 干净克隆后，按 README 可编辑安装成功，39 个 unittest、`run_demo.py` 与 `run_mcp_smoke.py` 全部退出 0；见 [`w6-cleanclone-check.txt`](gate0/evidence/w6-cleanclone-check.txt) 与 [`W6 公开交付记录`](docs/w6-public-release-2026-12-25.md)。
- **W5 真实异常响应已补证（0.1.0a3，判定不变）**：在一次性副本上用官方 `sch_SourcePrimitiveComponent.update` 把 R1 的 `Name` 写成 `20 kF`，重读确认错单位使目标 `target_not_met`（约束同时缺证 UNVERIFIED）→ 整体 **FAIL / 1**；用官方 `remove` 删掉 R1 后重读目标字段缺失 → **UNVERIFIED / 2**（violations=0、missing_evidence=2）。两例都关闭重开一致，仍由原判定代码给出；没有放宽算法。W5 当时新增 3 个真实异常回归测试，**当时测试 39 个通过**。见 [`W5 异常响应记录`](docs/w5-abnormal-evidence-2026-12-25.md)。
- **W4 导线证据防假通过已完成（0.1.0a3，当时测试 36 个）**：修复 W1 暴露的盲区——旧快照只含元件/引脚，未授权多加一根导线但引脚网不变时会被误判 PASS。现在 `gbyz normalize --wires <sch_PrimitiveWire.getAll 响应>` 把每个 WIRE 组的 `id/net/points` 纳入快照；`verify` 对缺少 `wires` 的快照判 **UNVERIFIED / 2**（`$wires` 缺证），不再默认没有导线。真实多余导线样本：目标与约束仍 PASS，但整体 **FAIL / 1**（2 条 wire 违例）；真实 AC-02 误合并 FAIL 现在有 12 条违例（10 条 unexpected_change 含 7 条 wire 叶路径 + 2 条 net_membership_changed）。旧 a2 旧代码对同一对快照实测 **误判 PASS**（`gate0/evidence/w4-old-a2-extra-wire-false-pass.json`），a3 已拦住。见 [`W4 导线证据记录`](docs/w4-wire-evidence-2026-12-25.md)。**a3 兼容性变化**：W0–W3 的旧快照没有 `wires`，原样保留作历史证据；交给 a3 验收器会缺证 UNVERIFIED，当前复跑请用 `gate0/w4_probes/snapshots/`。
- **W3 可提交版收尾（0.1.0a2，历史）**：新增一键只读演示入口 `python examples/run_demo.py`（AC-01 PASS/0、AC-02 FAIL/1、AC-04 UNVERIFIED/2、契约缺失 ERROR/3 → `DEMO OK`）；新增 Python 标准库 stdio MCP 服务 `gbyz-mcp`（协议 `2024-11-05`，唯一工具 `gbyz_verify`，`readOnlyHint:true`，不写 EDA、不修改证据）和真实子进程 smoke `examples/run_mcp_smoke.py`。W3 当时自动测试 30 个通过。演示视频 [`demo/gbyz-w3-demo.mp4`](demo/gbyz-w3-demo.mp4) 是 `0.1.0a2` 的**脚本回放、非实时录屏**，原样保留。见 [`W3 交付记录`](docs/w3-delivery-2026-12-25.md)。
- 版本边界：W3 只做交付与调用封装，**不新增 EDA 写入、不新增电气结论**；仍是没有模型的确定性验收器，未接入任何大模型 provider，也未宣称多厂商兼容。
- 干净克隆复验：从公开仓库提交 `393f659` 克隆到临时目录后，按 README 的 editable 安装、30 个单测、`run_demo.py` 和 `run_mcp_smoke.py` 均成功；见 [`w3-cleanclone-check.txt`](gate0/evidence/w3-cleanclone-check.txt)。
- 报名立项已提交，活动页显示「审核中」。
- **v0.1 alpha 垂直切片已实现**：Python 3.11+、仅标准库，包含官方 JLCEDA 网表响应规范化、契约护栏、确定性差异、约束复算、三态判定与 CLI/SDK。不是完整产品，也不替代 EDA 官方 DRC/ERC、仿真或实测。
- 真实 Gate 0 工程上，`gbyz verify` 对改前/改后官方网表给出 **PASS（退出码 0）**：唯一变化是 R1 的 `Name` 由 `10k` → `20k`，未改值与拓扑，`vout_nominal=4 V` 落在夹具范围 `[3.6, 4.4] V` 内。重开工程后的快照同样 PASS；格式修补候选 v2 重开后也 PASS。报告见 [`gate0/evidence/gbyz-ac01-result.json`](gate0/evidence/gbyz-ac01-result.json) 与 [`gate0/evidence/gbyz-ac01-v2-final.json`](gate0/evidence/gbyz-ac01-v2-final.json)。
- **当前工作区自动测试 54 个通过**：W11 干净克隆基线为 49 个（W10 新增 3 个：非实数乘方归类、非负底数正例、CLI 结构化 UNVERIFIED；W9 当时 46、W8 当时 43、W5 当时 39、W4 当时 36）；W12 再新增 5 个可选模型复核护栏（含逐任务单例校验），不改核心 `src/`。合成单测是护栏，不当真实 EDA 证据。详见 [`tests/test_verifier.py`](tests/test_verifier.py)、[`tests/test_mcp.py`](tests/test_mcp.py)、[`tests/test_w5_real.py`](tests/test_w5_real.py)、[`tests/test_acceptance_matrix.py`](tests/test_acceptance_matrix.py)、[`tests/test_model_review.py`](tests/test_model_review.py) 与 [`docs/acceptance.md`](docs/acceptance.md)。
- **W1 已补齐真实负例与防假通过证据**：AC-02 在 `gate0/w1-negative-merge2` 用官方 `sch_PrimitiveWire.create` 把 `DIV_MID` 误并入 `VIN`，`gbyz verify` 判 **FAIL / 退出 1**（targets/constraint PASS；3 项 unexpected_change + 2 项 net_membership_changed，missing=0）。AC-03 在真实副本调用 `updateAttribute` 得 `ok:true` 但重读 R1 仍 10k → **FAIL / 退出 1**。AC-04 真实 CLI 读取超时（`REQUEST_TIMEOUT`）→ **UNVERIFIED / 退出 2**（missing=4、violations=0）。AC-05 用真实改后快照 + 故意收紧的测试范围 → constraint **FAIL**；AC-06 真实快照重复运行两次报告字节一致。见 [`W1 误接线记录`](docs/w1-real-negative-2026-12-25.md)、[`W1 全量补全记录`](docs/w1-full-acceptance-2026-12-25.md) 与 [`w1-real-negative-summary.json`](gate0/evidence/w1-real-negative-summary.json)。
- **W2 易用性已落地（0.1.0a1）**：不改变 v0.1 的判定语义与退出码，新增 JSON `diagnosis`（指出首个违例、违例计数、缺证与下一步核对建议）、`provenance`（三份输入路径/字节数/SHA-256 与不含 `--out` 的复现命令）、`gbyz verify --format md` 证据报告、JSON 模式的结构化错误 `gbyz.error.v0` 与 `--debug`。对 W1 真实数据重新生成 PASS/FAIL/UNVERIFIED 三份报告，重复运行字节一致；说明与边界见 [`W2 易用性记录`](docs/w2-usability-2026-12-25.md)。
- **内部 Gate 0 已签核（2026-12-24）**：v1 的官方 `lceda-pro format validate` 原报 1 error / 1 warning / 1 info。已定位为参考生成器 A4 模板的悬空 OBJ 引用与缺 `CANVAS`；仅修这两处格式的 v2 候选重开并通过严格官方校验（`--fail-on-problem` 退出 0，0 error / 0 warning，余 1 条跨文档 `REF_UNVERIFIABLE` info），电气内容未改。见 [格式修补记录](docs/gate0-format-remediation-2026-12-24.md) 与 [Gate 0 技术取证结果](docs/gate0-result-2026-12-24.md)。上游生成器缺陷未修，v1 仍保留为失败基线。
- 环境/取证记录：[Gate 0 环境检查](docs/gate0-environment-2026-12-24.md)、[Gate 0 技术取证结果](docs/gate0-result-2026-12-24.md)。实施思路与验证计划见 `docs/report/` 的 v0.1 报告（规划稿，部分状态已被本页更新）。

## 要解决的问题

AI Agent 或脚本改完原理图后，`invoke` 返回 `ok:true` 只说明代码执行了，不等于修改已经保存成期望的工程证据。常规 DRC/ERC 检查当前设计是否违反规则，不直接回答「这次只改一个电阻，是否只动了预定对象，分压输出是否仍满足约束」。

改必有证在改版前读取变更契约，改版后从官方网表独立取证，按元件/引脚/网络对账并复算确定性约束，给出三态结论：

| 判定 | 含义 | 退出码 |
|---|---|---:|
| `PASS` | 证据完整、目标变化均发生、保护项未变、约束满足 | 0 |
| `FAIL` | 有已确认的契约违反 | 1 |
| `UNVERIFIED` | 未确认违反，但证据不足，不能通过 | 2 |
| `ERROR` | 输入、契约或工具错误，与设计判定分开报告 | 3 |

证据不足绝不判通过。核心判定不依赖大模型。

## 快速开始（Windows / PowerShell，当前 0.1.0a5）

> **a5 版本提示**：下列快速开始的 W4 命令使用带真实导线证据的快照。更下方标为 W1 的历史命令属 0.1.0a2；旧快照没有 `wires`，用当前 0.1.0a5 直接运行会因缺证判 UNVERIFIED，历史证据原样保留、不要覆盖。W10 相对 a4 只修正约束求值把非实数异常漏成 `error.kind=internal` 的归类，合法样例的 PASS/FAIL 命令与输出含义不变；W8 的 a4 契约字段护栏保留。当前版本的 W4 命令见 [`W4 导线证据记录`](docs/w4-wire-evidence-2026-12-25.md)。

仓库根目录执行：

```powershell
python -m pip install wheel
python -m pip install -e . --no-build-isolation

# W12 工作区 54 个测试（W11 干净克隆基线 49 个）；含新增的 5 个可选模型复核测试
python -m unittest discover -s tests -v

# W9：一条命令复跑 14 条真实 CLI 验收用例，预期末行 MATRIX OK: 14/14 passed
python examples/run_acceptance_matrix.py

# W3 一键只读演示：4 个子进程输入/预期退出码 0 / 1 / 2 / 3
python examples/run_demo.py

# W3 Agent 入口 smoke：真实启动 stdio MCP 子进程并调用 gbyz_verify
python examples/run_mcp_smoke.py

# 当前 W4 AC-01：真实改前 / 改后快照（含官方导线证据）+ 契约
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w4_probes/snapshots/after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format text

# W4 新增保护：只多出一根未授权导线、引脚网没变，仍判 FAIL
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w4_probes/snapshots/extra-wire-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md
```

预期要点（已在本机实际运行，退出码 0）：

```text
判定: PASS (exit 0)
[PASS] target R1.value: '10k' -> '20k'
[PASS] constraint vout_nominal: vout_nominal = 4 V 在 [3.6, 4.4] V 内
汇总: targets=1, constraints=1, unexpected_changes=0, missing_evidence=0, violations=0
```

当前 W4 真实 AC-02 负例（预期 FAIL，退出码 1；已实际运行）：

```powershell
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w4_probes/snapshots/merge2-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format text
```

预期要点：`判定: FAIL (exit 1)`；targets/constraints 均 PASS；10 项 `unexpected_change`（3 条引脚 net 从 DIV_MID 变 VIN + 7 条 wire 叶路径）与 2 项 `net_membership_changed`；`missing_evidence=0`。

当前 W5 新增的两条真实异常输入（0.1.0a3；输入来自官方 API 的一次性副本取证）：

```powershell
# 错单位：target 确认不符 + 约束缺证 → FAIL / 1
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w5_probes/bad-unit-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format text

# 目标 R1 字段缺失：约束也不能复算 → UNVERIFIED / 2
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w5_probes/removed-r1-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format json
```

预期第一条 `FAIL / exit 1`（targets_failed=1、missing_evidence=1、violations=1）；
第二条 `UNVERIFIED / exit 2`（violations=0、missing_evidence=2）。取证脚本、原始响应、重开证据与完整说明见
[`W5 异常响应记录`](docs/w5-abnormal-evidence-2026-12-25.md)。

以下 AC-03～AC-05 的命令是 **W1（0.1.0a2）历史证据**，旧快照没有 W4 的 `wires` 字段，用 a3 复跑会 UNVERIFIED；需要当前复跑时先用 W4 的 `normalize --wires` 补齐真实导线证据。历史命令保留：

真实 AC-03 假回执（0.1.0a2 历史；预期 FAIL，退出码 1）：用 `gate0/w1_probes/w1-ac03-action-response.json` 证明官方 `updateAttribute` 回 `ok:true` 后，对 before / after 同值快照执行：

```powershell
gbyz verify --before gate0/w1_probes/w1-ac03-before.snapshot.json `
  --after gate0/w1_probes/w1-ac03-reopen.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format text
```

真实 AC-04 超时（预期 UNVERIFIED，退出码 2；已实际运行）：先 `gbyz normalize --response gate0/w1_probes/w1-ac04-timeout-response.json --out <snapshot>`，再用 before 与超时快照跑 `gbyz verify --contract examples/contracts/gate0-ac01.json`；结果为 `missing_evidence=4, violations=0`。

AC-05 约束失败（预期 FAIL，退出码 1；真实改后快照 + 测试夹具）：改用 `--contract examples/contracts/w1-ac05-tight-bound.json`，`targets` PASS、`constraints_failed=1`（4 V 不在测试带 [3.0,3.6] V 内）。完整命令、原始响应与 SHA-256 见 [W1 全量补全记录](docs/w1-full-acceptance-2026-12-25.md)。

- `--format text|json|md` 分别输出终端摘要、机器可读结果（含 `diagnosis`/`provenance`）或 Markdown 证据报告；`--out <file>` 另写 UTF-8 文件；`--debug` 将 traceback 保留到 stderr。
- `verify --format json/md` 遇到契约/格式/文件/内部错误时，stdout 为 `gbyz.error.v0`（`ok:false`、`exit_code:3`、`error.kind/message`），可与 `PASS/FAIL/UNVERIFIED` 严格区分。
- 改前/改后输入可以是官方 CLI `SCH_Netlist.getNetlist("JLCEDA")` 的保存结果，也可以是 `gbyz normalize` 产生的规范化快照；两者不得混用不同 schema。
- `gbyz --help`、`gbyz verify --help`、`gbyz normalize --help` 可查看参数。
- Agent 只读入口：`gbyz-mcp`（或 `python -m gbyz.mcp_server`）走 stdio 换行分隔 JSON-RPC；支持 `initialize`、`tools/list`、`tools/call`，工具名 `gbyz_verify`，参数为 `before`、`after`、`contract`（必填字符串）与 `output_format: md|json|text`（默认 `md`）。`FAIL`/`UNVERIFIED` 是**合法工具结果**（`isError:false`），只有参数/文件/契约错误才 `isError:true` 并返回 `gbyz.error.v0` 文本。服务只读、无网络；不要把它暴露到不受信任的远程接口。
- SDK 可用：`from gbyz import load_snapshot, normalize_netlist_response, load_contract, verify_snapshots, build_diagnosis, build_provenance, render_markdown`。

## v0.1 alpha 实际实现了什么

| 能力 | 实现 |
|---|---|
| 官方快照规范化 | 读 JLCEDA 网表响应 `value.jlceda`，按位号排序，提取 value/Name、器件、封装属性与 pin→net；不把页面 title block 时间等易变字段纳入判定 |
| 契约护栏 | 严格限 `gbyz.contract.v0` 字段：顶层/target/constraint 的未知字段、缺少 `constraints`、非文本 `description` 都按契约错误 ERROR/3 拒绝；空约束须显式 `[]`；表达式经 AST 白名单，只允许数值、变量和算术运算，拒绝函数调用、属性访问与任意代码 |
| 差异审计 | 规范化对象逐叶比较；目标映射到业务路径 `components.<位号>.props.Name`；列出预期变更、意外变更、网络成员变化 |
| 约束复核 | 解析 `k`/`M`/`Ω`/`V` 等基本单位，用改后快照字段与契约输入复算；报告给变量、表达式、代入过程、结果与范围 |
| 三态判定 | 已确认违约优先 `FAIL`；否则证据缺失 `UNVERIFIED`；全部条件满足才 `PASS`；契约/格式/工具错误 `ERROR` |
| CLI | `gbyz normalize`；`gbyz verify --before --after --contract [--format text\|json\|md] [--out] [--debug]`，退出码 0/1/2/3；JSON 追加 `diagnosis` 与 `provenance`，另有 Markdown 证据报告与结构化错误 |

实现是单页 JLCEDA 网表 + 导线组的最小垂直切片，源码在 [`src/gbyz/`](src/gbyz/)，契约样例 [`examples/contracts/gate0-ac01.json`](examples/contracts/gate0-ac01.json)。

## 已知限制（不把这些说成已完成）

- 只验原理图 JLCEDA 网表；尚无 PCB 几何/DRC 差异，也不解析 PCB 文件。
- 不自己执行改值；写入/等待/重开取证仍由官方 CLI 操作和人工编排完成。W3 新增的是**只读** stdio MCP 封装 `gbyz-mcp`；W12 的模型复核脚本也不调用模型 API，只准备输入并校验外部保存的响应。核心没有多模型接入，也未验证多厂商兼容；没有把演示说成自动改板。
- 只解析 `JLCEDA` 网表；其它 export 类型不支持；BOM 只通过已保存属性间接核对，不生成制造 BOM。
- 约束表达式仅适用于简单确定性算术；不做量纲推导、不确定度分析、器件应力签核或电路性能证明。
- W8 只收紧**契约作者输入**的形状与未知字段（fail-closed）；不验证契约引用的位号/字段是否真实存在、数值是否符合器件规格或物理意义，仍按原证据/缺证与判定规则处理。
- W1 范围内 AC-01～AC-04 已有真实 EDA/CLI 闭环，AC-05 是真实快照上的测试验收带越界，AC-06 是真实快照重复运行一致；W5 又补了真实错单位 (`20 kF`) 与真实缺目标字段（官方 remove R1）两条异常输入，均未改变判定语义。其它异常字段/多字段组合仍由合成测试护栏覆盖，不宣称全部 EDA 错误都已实测。Gate 0 的格式阻断已用候选 v2 解除；PCB/DRC、真实器件规格签核、仿真/打样/载流实测、多模型接入等仍未完成。
- 报名的模型厂商字段留空；核心工具不依赖大模型，若要宣称多厂商兼容须另行提供实测记录。
- W2 的 `diagnosis.next_checks` 只是针对结构化违例/缺证的核对建议，不是自动修复或放行依据；W2 未新增 EDA 写入或硬件结论，沿用 W1 真实证据。

## 目录

```text
.
├─ README.md
├─ LICENSE                              # Apache License 2.0
├─ pyproject.toml
├─ docs/
│  ├─ acceptance.md                    # 验收表（部分项已更新）
│  ├─ gate0-environment-2026-12-24.md  # 实测环境与缺口
│  ├─ gate0-result-2026-12-24.md        # 改值/重开/差异的手工取证
│  ├─ gate0-format-remediation-2026-12-24.md # v1 官方校验告警与候选 v2 修补
│  ├─ w1-real-negative-2026-12-25.md  # W1：真实误接线（DIV_MID→VIN）判 FAIL
│  ├─ w1-full-acceptance-2026-12-25.md # W1：真实假回执/超时、约束失败与重跑一致
│  ├─ w2-usability-2026-12-25.md       # W2：diagnosis、provenance、Markdown 与结构化错误
│  ├─ w3-delivery-2026-12-25.md        # W3：演示入口、MCP、视频与复现
│  ├─ w4-wire-evidence-2026-12-25.md   # W4：导线证据、缺证 fail-closed 与假通过盲区
│  ├─ w5-abnormal-evidence-2026-12-25.md # W5：真实错单位 / 缺目标字段与边界
│  ├─ w6-public-release-2026-12-25.md   # W6：许可、公开材料与最终干净克隆复验
│  ├─ w7-final-demo-2026-12-25.md       # W7：v0.1.0a3 最终演示刷新
│  ├─ w8-contract-guard-2026-12-25.md   # W8：v0.1.0a4 契约字段护栏收紧
│  ├─ w9-acceptance-matrix-2026-12-25.md # W9：14 条可执行验收矩阵
│  ├─ w10-arithmetic-boundary-2026-12-25.md # W10：v0.1.0a5 非实数求值归为 UNVERIFIED 缺证
│  ├─ w12-model-review-2026-12-25.md    # W12：可选只读模型复核；4/4 响应匹配但调用报429
│  └─ report/                          # 实施思路与验证计划 v0.1（规划稿）
├─ demo/
│  ├─ README.md                          # 视频说明与统一话题（含章节、复现、边界）
│  ├─ gbyz-v0.1.0a3-demo.mp4            # W7：v0.1.0a3 最终回放（32.73 s，非实时录屏）
│  ├─ gbyz-v0.1.0a3-demo-cover.png       # W7 最终回放封面
│  ├─ capture_w7_transcripts.py         # W7：真实子进程重新采集 demo/MCP transcript
│  ├─ build_demo_video_a3.py            # W7：a3 最终回放构建脚本
│  ├─ gbyz-w3-demo.mp4                 # 30s 真实输出回放（非录屏）
│  ├─ gbyz-w3-demo-cover.png
│  └─ build_demo_video.py              # 可选：视频构建脚本（Pillow + ffmpeg）
├─ examples/
│  ├─ run_demo.py                      # 一键只读演示
│  ├─ run_mcp_smoke.py                 # MCP 真实子进程 smoke
│  ├─ acceptance-matrix.v1.json        # W9：14 条验收用例声明
│  ├─ run_acceptance_matrix.py         # W9：真实 CLI 验收矩阵运行器
│  ├─ model-review-cases.v1.json        # W12：只读复核四例与不发给模型的预期
│  ├─ run_model_review.py              # W12：准备、单例压缩、响应确定性校验
│  └─ contracts/                       # 可运行契约样例
├─ gate0/                              # 赛事期间新建的试验工程、原始快照、证据
├─ src/gbyz/                          # v0.1 alpha 实现
└─ tests/                             # 工作区 54 个 unittest（W11 基线 49，W12 新增 5 个模型复核测试）
```

## 权威依据与边界

- 活动规则以 2026-12-24 查询的活动页、FAQ 与参赛须知为准。
- CLI、API 与 `.eprj3` 细节只认本机安装版本的 `--help` / `doc` 输出；规划报告里的接口名不当作现行规格。
- 12 V 与 `[3.6, 4.4] V` 是测试夹具的契约输入与验收带，不是电源实测值或器件/系统规格签核。
- 原始证据、哈希与已确认/未确认项见 [Gate 0 技术取证结果](docs/gate0-result-2026-12-24.md)。
