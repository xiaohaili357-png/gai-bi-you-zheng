# v0.1 验收表（2026-12-25，W11 提交前最终复验）

> **当前版本 0.1.0a5（W10 契约算术边界、W9 可执行验收矩阵、W8 契约护栏；判定规则不变）**：W4 补上 W1 暴露的导线盲区；W5 用真实官方 API 响应补齐错单位与目标字段缺失两类异常输入；W6 只补许可、演示说明与最终干净克隆复验；W7 只刷新最终演示回放（录制版本为 a3）；W8 收紧契约作者输入校验：未知字段、缺少 `constraints`、非文本 `description` 一律结构化 ERROR/3，不再静默忽略，版本升到 a4；W9 把既有真实快照、W8 契约负例与输入错误收拢为 14 条一键复跑的验收矩阵；W10 修正约束算术求值边界：语法合法但代入后得非实数（`(-1) ** 0.5`）时旧 a4 冒泡为 `error.kind=internal`，现在判 **UNVERIFIED / 2**，`missing_evidence=1, violations=0`，非负底数 `4 ** 0.5 = 2 V` 的合法控制例仍 PASS / 0，版本升到 a5。W0–W3 的记录与原始快照按当时版本保留；旧快照没有 `wires`，当前 a5 下会缺证判 UNVERIFIED，不作为当前 PASS 证据。W11 为提交前的干净克隆最终复验与提交清单，不改代码、判定或版本。W5–W11 验收见文末。

> 更新：2026-12-25（W5）。**真实证据闭环：AC-01 改值 PASS、AC-02 误接线 FAIL、AC-03 假回执 FAIL、AC-04 CLI 超时 UNVERIFIED；W5 再补真实错单位 FAIL 与真实目标字段缺失 UNVERIFIED。** AC-05 用真实改后快照 + 故意收紧的测试验收带（非工程规格）；AC-06 用真实快照重复运行一致；合成单测仍保留并明确标注，不冒充真实 EDA 响应。
>
> 证据：[`gbyz-ac01-result.json`](../gate0/evidence/gbyz-ac01-result.json)、[`gbyz-ac01-report.txt`](../gate0/evidence/gbyz-ac01-report.txt)、[`test_verifier.py`](../tests/test_verifier.py)、[Gate 0 手工取证结果](gate0-result-2026-12-24.md)、[Gate 0 格式修补记录](gate0-format-remediation-2026-12-24.md)、[W1 误接线记录](w1-real-negative-2026-12-25.md)、[W1 全量补全记录](w1-full-acceptance-2026-12-25.md)。v1 的官方 `format validate` 原报 1 error / 1 warning / 1 info，已通过只修两处格式的候选 v2 解除（严格模式退出 0，0 error / 0 warning，余 1 条 info）。

## 硬性前提

- 只用赛事期间新建的独立工程；旧工程、旧记录不充作新成果。
- 每次写入经官方 CLI/typed action，写入后按官方等待屏障确认持久化，再重读/重开取证；回执 `ok:true` 不是成功证据。
- 工程由编辑器打开时不直接写 `.eprj3` 磁盘文件。
- 同一份规范输入重复运行时，规范化差异与判定必须一致；时间戳、耗时等运行信息不参与判定。
- `UNVERIFIED`、`ERROR` 都不得显示为 `PASS`。

| 编号 | 场景 / 操作 | 预期判定 | 关键检查点 | 执行状态（2026-12-25） |
|---|---|---|---|---:|
| AC-01 | 用官方 CLI 把分压上臂 R1 由 10 kΩ 改为 20 kΩ；其余元件、连接不动；等待并重读 | `PASS` / 退出 0 | 唯一预期差异是 R1.value；目标变化存在；分压复算在契约范围内；其余网络/BOM相关属性不变 | **自动验收通过：真实 v1 改前/改后官方快照；重开快照也 PASS；修补候选 v2 重开后 PASS** |
| AC-02 | 模拟误改：拉长导线或修改连接，使两个原本独立的网络合并 | `FAIL` / 退出 1 | 准确列出被合并网络与受影响引脚；出现受保护项变化时不能判 PASS | **真实 EDA 负例通过**：`gate0/w1-negative-merge2` 用官方 `sch_PrimitiveWire.create` 把 `DIV_MID` 并入 `VIN`，`gbyz verify` 判 **FAIL / 退出 1**（targets PASS、constraint PASS；3 项 unexpected_change + 2 项 net_membership_changed，missing=0）；关闭重开后快照一致。见 [W1 真实负例记录](w1-real-negative-2026-12-25.md)。另有合成测试保留。 |
| AC-03 | invoke 返回 ok:true，但按官方要求等待后重读，R1 还是旧值 | `FAIL` / 退出 1 | 不能用回执当成功证据；报告写明重读仍缺目标变化；若根本读不到结果则归 AC-04 | **真实 EDA 负例通过**：`gate0/w1-ac03-false-receipt` 调 `updateAttribute(key="Name", valueVisible=false)` 得 `ok:true`；等持久化+一致屏障并等 2s，R1 仍 10k、after==before；`gbyz verify` 判 FAIL/退出1（`target_not_met` + `constraint_failed`，missing=0）；关闭重开后快照一致。见 [W1 全量补全记录](w1-full-acceptance-2026-12-25.md)。 |
| AC-04 | 读取超时、快照缺失或所需字段/单位无法确定 | `UNVERIFIED` / 退出 2 | 报告指出缺的证据；不得因「没发现错误」就判 PASS | **真实 CLI 超时通过**：在真实会话上延迟读取、`--timeout 300` → `REQUEST_TIMEOUT`；规范化保留错误码，`gbyz verify` 退出 **2 / UNVERIFIED**，`missing_evidence=4, violations=0`。超时后重读仍正常且与 before 一致。W5 补真实错单位（`20 kF` → 目标 FAIL、约束缺证 → 整体 FAIL/1）与真实缺目标字段（官方 remove R1 → UNVERIFIED/2）；其它异常组合仍由合成单测覆盖。 |
| AC-05 | R1 目标值确实改对了，但按契约公式复算，分压输出超出给定范围 | `FAIL` / 退出 1 | 目标改变项存在，但约束不满足；整体仍为 FAIL，并展示代入值与计算过程 | **真实改后快照 + 测试夹具**：`examples/contracts/w1-ac05-tight-bound.json` 故意把范围收紧为 [3.0,3.6] V（非工程规格）；target PASS、constraint FAIL（4 V 超界）、unexpected=0、violations=1、退出1；报告含 substitution。 |
| AC-06 | 将同样的输入重新排序或重复运行两次 | 判定一致 | 规范化差异与判定相同；只有时间、耗时等运行信息可变 | **真实快照重复运行通过**：同一 before/after/contract 连续 `--format json` 两次，均退出0、报告字节一致（SHA-256 `B3DB4B75…54C7`）。合成重排单测仍通过。 |

活动规则至少要求 3 个可运行测试案例。W10 后当前可重复运行的自动测试共 **49 个**通过（W10 新增 3 项算术边界/CLI 回归；W9 当时 46、W8 当时 43、W5 当时 39；见 `python -m unittest discover -s tests -v`）；AC-01～AC-04 另有真实 EDA/CLI 证据，W5 另补真实错单位/缺目标字段两类异常响应，AC-05/AC-06 分别使用真实快照+测试验收带与真实快照重复运行。合成单测仍是护栏，不作为真实 EDA 证据。

## v0.1 完成定义（DoD）

- [x] 公开仓库可从干净目录克隆，按 README 安装并运行成功；每个案例有明确命令与预期结果。— 2026-12-25 从提交 `393f659` 的公开仓库克隆到临时目录，`pip install -e . --no-build-isolation`、30 个单测、`run_demo.py`、`run_mcp_smoke.py` 均退出 0；见 `gate0/evidence/w3-cleanclone-check.txt`。
- [x] 在真实新建的 `.eprj3` 工程上，用官方 CLI 完成 AC-01～AC-04，实际判定与退出码符合预期。— AC-01 真实 PASS、AC-02/AC-03 真实 FAIL、AC-04 真实 CLI 超时 UNVERIFIED 已闭环；W5 真实错单位也给出 FAIL/1，真实缺目标字段给出 UNVERIFIED/2。
- [x] 证据不足、读取超时、字段未知时绝不输出 PASS；输入错误不被混同为设计 PASS/FAIL。— 真实超时、W5 错单位、W5 缺目标字段，以及合成字段/未知单位测试覆盖。
- [x] 报告中的差异、复算数值和命令可被第三人重做；原始快照与日志保留且能对应到代码版本。— 原始证据已随仓库公开；干净克隆按 README 重跑得到同样 PASS/FAIL/UNVERIFIED/ERROR 退出码与 `DEMO OK`。
- [x] 同一规范输入重复运行得到相同差异与判定；所有示例来自真实运行，没有写死输出冒充结果。— AC-06 真实快照重复运行字节一致；AC-03 重开一致；W5 两个真实异常快照关闭重开后一致；演示与集成测试回放真实 W1 快照，其余合成护栏明确标注。
- [x] README 明确写出已实现功能、限制、未完成项；演示视频只展示实际跑通的范围。— 0.1.0a2 README 与 [W3 交付记录](w3-delivery-2026-12-25.md) 已列出边界；视频逐行回放真实 AC-01/02/04 与错误路径的实际输出。

## 当前未解决

1. 客户端 `format validate` 对 v1 的原始输出曾报 `REF_DANGLING`、`COMPANION_MISSING`、`REF_UNVERIFIABLE`；已由候选 v2 解除（1 info `REF_UNVERIFIABLE` 仍为跨文件提示），上游生成器缺陷未修，v1 保留作失败基线；见 [格式修补记录](gate0-format-remediation-2026-12-24.md)。
2. W1 约定范围已补齐，W5 又补上真实 EDA 的错单位 (`20 kF`) 与真实缺目标字段（官方 remove R1）两类异常响应（见 [W5 异常响应记录](w5-abnormal-evidence-2026-12-25.md)）。其它未逐一实测的字段/组合仍只由合成单测覆盖，不能写成全部实测。
3. W1 时尚未打包的干净目录复现、演示视频与 MCP 只读封装已在 W3 收尾（见文末 W3 验收）；可选模型接入/多厂商实测仍未完成，核心验收仍是单页 JLCEDA 网表。

## W2 易用性验收（2026-12-25，0.1.0a1）

W2 只追加解释、渲染、来源与错误表示，不改变判定算法或退出码，也不产生新的 EDA/硬件实测结论。以下是本阶段可复现的验收点，输入仍是 W1 真实证据；详见 [W2 易用性记录](w2-usability-2026-12-25.md)。

| 编号 | 能力 | 验收结果 |
|---|---|---|
| W2-D1 | 判定解释 | AC-01/AC-02/AC-04 的 JSON 结果均含 `diagnosis`（`gbyz.diagnosis.v0`）；FAIL 报告能定位首个违例路径并列出五条违例的分组计数；UNVERIFIED 只列四条缺证与核对建议，不暗示通过。 |
| W2-D2 | Markdown 报告 | `--format md` 对 AC-01/AC-02/AC-04 输出可读报告；含判定、目标/约束、违例路径、缺失证据、来源哈希与复现命令；证据在 `gate0/evidence/w2-*.md`。 |
| W2-D3 | 来源与复现 | JSON `provenance` 含 before/after/contract 的路径、字节数、SHA-256 与工具版本；`reproduce.argv` 不包含 `--out`。输入不存在时 `--format json` 返回一行 `gbyz.error.v0`，退出 3。 |
| W2-D4 | 回归与确定性 | 22/22 unittest 通过（原 17 + 新 5）；同一 AC-01 输入重复运行的 JSON 与 Markdown 报告均字节一致；W1 AC-01～AC-04 原判与退出码不变。 |
| W2-D5 | 边界清楚 | 文档明确：`next_checks` 只是核对建议，不参与判定、不自动修复；本阶段没有新的真实 EDA 响应、没有扩大功能范围。 |

## W3 可提交版验收（2026-12-25，0.1.0a2）

W3 只包装已有 W0–W2 证据和程序：没有新 EDA 写入、没有新电气结论/模型接入。详见 [W3 交付记录](w3-delivery-2026-12-25.md)。

| 编号 | 能力 | 验收结果 |
|---|---|---|
| W3-D1 | 一键演示入口 | `python examples/run_demo.py` 退出 0；真实子进程读取 W1 快照/契约：AC-01 PASS/0、AC-02 FAIL/1、AC-04 UNVERIFIED/2、缺失契约 ERROR/3；输出 `DEMO OK`。见 `gate0/evidence/w3-demo-transcript.txt`。 |
| W3-D2 | 只读 MCP 封装 | `python examples/run_mcp_smoke.py` 退出 0；`initialize` 返回协议 `2024-11-05`、`serverInfo.version=0.1.0a2`；`tools/list` 仅 1 个 `gbyz_verify`，`readOnlyHint=true`；真实 AC-02 调用返回 `isError=false, verdict=FAIL, exit_code=1, violations=5, missing=0`、primary=`components.R1.pins.2.net`。见 `gate0/evidence/w3-mcp-smoke.txt`。 |
| W3-D3 | 回归与协议测试 | 30/30 unittest 通过（22 W2 + 8 MCP 协议/子进程测试）；`initialize`/notifications/tools list/真实 tools call/非法工具/缺契约结构错误/stdio 往返均覆盖。见 `gate0/evidence/w3-unittest.txt`。 |
| W3-D4 | 演示视频 | `demo/gbyz-w3-demo.mp4`：1280×720、15 fps、H.264、约 30.2 s；逐行回放真实 `w3-demo-transcript.txt` 与 `w3-mcp-smoke.txt` 输出（**非实时录屏**）；包含 PASS/FAIL/UNVERIFIED/ERROR、真实 AC-01/AC-02/AC-04、MCP smoke 与复现命令。 |
| W3-D5 | 文档与边界 | README、本表、W3 交付记录写清命令、预期、版本、证据和未完成项；视频只展示已跑通范围；未宣称 PCB/DRC、多模型、多厂商或真实改板自动化。 |
| W3-D6 | 干净克隆复验 | 从公开仓库提交 `393f659` 克隆到新临时目录，按 README 可编辑安装；30 个单测、`run_demo.py` 与 `run_mcp_smoke.py` 均退出 0。见 `gate0/evidence/w3-cleanclone-check.txt`。 |

## W4 导线证据验收（2026-12-25，0.1.0a3）

W4 只扩展了快照证据输入与「缺 `wires`」缺证处理；没有新做 EDA 写入，W1 原始实测记录不改。

| 编号 | 场景 / 操作 | 实测结果 |
|---|---|---|
| W4-A1 | 真实 W1 多余导线状态（`w1-negative-merge`，6 个 WIRE 组，引脚网与原基线相同） | a2 旧代码实际误判 PASS/0；a3 判 **FAIL/1**：targets PASS、constraints PASS，`unexpected_changes=2, violations=2, missing_evidence=0`，两条都指向新增 WIRE 组 `3b0e0350e63d3d4c` 的 net/points。 |
| W4-A2 | 缺 `wires` 的快照（历史 W1/W3 输入） | a3 **UNVERIFIED/2**，`missing_evidence=1` 为 `$wires`、`violations=0`，不再默认「没有导线」。 |
| W4-A3 | 导线 API 返回失败 / 无 value | 生成 `$wires.ok` 缺证 gap，整单 UNVERIFIED；不冒充无导线。 |
| W4-A4 | 真实 AC-01 改值 + 真实导线 | W4 前后均含 5 个真实 WIRE 组，`PASS/0`；重开 after 快照也 PASS。 |
| W4-A5 | 真实 AC-02 误合并 + 真实 WIRE 组 | `FAIL/1`：targets/constraints PASS；10 条 unexpected_change（3 条引脚 net + 7 条 wire 叶路径）+ 2 条 net_membership_changed，`missing_evidence=0`，violations=12（相比 a2 的 5 是新增了导线证据，不是放宽）。 |
| W4-A6 | 回归、演示、MCP | unittest **36/36**；`examples/run_demo.py` 退出 0、`DEMO OK`；`examples/run_mcp_smoke.py` 退出 0，serverInfo.version=0.1.0a3，AC-02 返回 `FAIL, exit_code=1, violations=12, missing=0`。 |
| W4-A7 | 规范化与确定性 | 真实 `sch_PrimitiveWire.getAll()` 响应的 `line` 只删相邻重复点；WIRE 组按 id 排序稳定；只改顺序结果相同；坏坐标/重复 id 抛 `SnapshotFormatError`。`gbyz normalize --wires` 已新增。 |

证据入口：`gate0/evidence/w4-*.{json,md,txt}`、`gate0/w4_probes/wires-*.json`、`gate0/w4_probes/snapshots/*.snapshot.json`。测试命令：
`python -m unittest discover -s tests -v`（当前 36 tests OK）。边界仍是单页 JLCEDA 网表 + 导线组对账，不验 PCB 几何/DRC、线宽/间距/载流、器件规格或电路功能。

## W5 真实异常响应验收（2026-12-25，0.1.0a3，判定代码未改）

W5 用一次性副本 `gate0/w5-bad-unit` 与 `gate0/w5-removed-r1` 做真实官方 API 写入/删除，只新增异常输入的原始证据与 3 项回归测试；不改判定算法、退出码或主工程。

| 编号 | 场景 / 操作 | 实测结果 |
|---|---|---|
| W5-A1 | 真实错单位：官方 `sch_SourcePrimitiveComponent.update` 把 R1.Name 设为 `20 kF`，等待并重读 | **FAIL / 1**：targets_failed=1（`target_not_met`，after=`20 kF`）、constraints_failed=0、missing_evidence=1（`constraint.vout_nominal.variable.R1`）、unexpected_changes=0、violations=1。关闭重开后一致，仍 FAIL/1。见 `gate0/evidence/w5-bad-unit-verify.{json,md}`。 |
| W5-A2 | 真实缺目标字段：官方 `sch_SourcePrimitiveComponent.remove` 删除 R1（withWires=false），重读 R1 为 `PRIMITIVE_NOT_FOUND`、JLCEDA 网表只剩 R2/TP1 | **UNVERIFIED / 2**：violations=0、missing_evidence=2（after `components.R1.props.Name`、after `constraint.vout_nominal.variable.R1`）、target after=None。关闭重开后一致，仍 UNVERIFIED/2。见 `gate0/evidence/w5-removed-r1-verify.{json,md}`。 |
| W5-A3 | 未生效尝试（不计证据） | `w5-missing-name` 省略 Name、`w5-empty-props` 用 `properties:{}` 都被官方编辑器补回 Name=20k；保留原始响应用于排查，不写入验收计数。 |
| W5-A4 | 回归 | `tests/test_w5_real.py` 3 项 + 原 36 项，共 **39 tests OK**；证据 `gate0/evidence/w5-unittest.txt`。 |

W5 的边界：错单位的整体 FAIL 不是「所有检查都 PASS」——约束因 R1 值不可换算为电阻而缺证，仍被 report 的 UNVERIFIED 明细列出；目标违例 precedence 优先，所以整体 FAIL。缺目标字段的样例没有 PASS 也没有 FAIL（violations=0），是 UNVERIFIED。全部错误路径仍是 fail-closed。

## W6 公开交付与干净克隆验收（2026-12-25，v0.1.0a3，判定代码未改）

W6 只补齐许可、公开材料索引与最终复验，不改判定、快照 schema、退出码或版本号；详见 [`W6 公开交付记录`](w6-public-release-2026-12-25.md)。

| 编号 | 交付项 | 实测结果 |
|---|---|---|
| W6-A1 | 开源许可 | 新增标准 Apache License 2.0 [`LICENSE`](../LICENSE)（SHA-256 `9B5E7703…0B09`）；README 与 `pyproject.toml` 标明 Apache-2.0，`pip show` 的 License 字段为 `Apache-2.0`。 |
| W6-A2 | 演示视频说明与统一话题 | 新增 [`demo/README.md`](../demo/README.md)，写明非实时回放、四类结果与异常处理、真实输入、复现命令和边界，并保留 `#嘉立创EDA AI生态热身赛`；README 首部同样保留统一话题。视频本体仍为 `v0.1.0a2` 的 30.2 s 原始回放。 |
| W6-A3 | 最终干净克隆复验 | 从公开提交 `e40371c` 克隆到全新临时目录；`pip install -e . --no-build-isolation` exit 0，安装后 `gbyz.__file__` 指向克隆目录且版本 `0.1.0a3`；39/39 unittest OK；`run_demo.py` exit 0 且 `DEMO OK`；`run_mcp_smoke.py` exit 0；`git status` 干净。证据 [`w6-cleanclone-check.txt`](../gate0/evidence/w6-cleanclone-check.txt)。 |
| W6-A4 | 赛事要求对照 | W6 记录逐项列出已有证据与剩余外部动作：仓库、README/验收表、至少 3 个可运行案例、视频说明、许可证已在仓库；未宣称模型实测、PCB/DRC、仿真或最终官网提交已完成。 |

W6 的边界：不回改 W0–W5 的判定语义与取证结论；干净克隆复验不能替代主办方评审或真实改板验证；视频若另在站外发布，发布简介仍须由发布者保留统一话题。

## W7 最终演示刷新验收（2026-12-25，v0.1.0a3，判定代码未改）

W7 只将当前演示材料从历史 `v0.1.0a2` 刷新到 `v0.1.0a3`；W3 的 30.2 s 旧视频原样保留作历史，不再代表当前版本；详见 [`W7 最终演示记录`](w7-final-demo-2026-12-25.md)。

| 编号 | 交付项 | 实测结果 |
|---|---|---|
| W7-A1 | 当前版本视频 | [`demo/gbyz-v0.1.0a3-demo.mp4`](../demo/gbyz-v0.1.0a3-demo.mp4)，1280×720、15 fps、H.264/yuv420p、32.73 s、669,902 B；由真实命令输出逐行回放渲染，明确标注**非实时录屏**。 |
| W7-A2 | 真实 transcript 刷新 | `demo/capture_w7_transcripts.py` 真实子进程运行 `examples/run_demo.py` 与 `examples/run_mcp_smoke.py`，产物 [`w7-demo-transcript.txt`](../gate0/evidence/w7-demo-transcript.txt) / [`w7-mcp-smoke.txt`](../gate0/evidence/w7-mcp-smoke.txt) 均 exit 0；仍为 AC-01 PASS/0、AC-02 FAIL/1（**12** 条违例）、AC-04 UNVERIFIED/2（缺证 **5**）、契约缺失 ERROR/3；MCP AC-02 返回 FAIL，`isError=false`。 |
| W7-A3 | AC-02 完整展示 | 12 条违例来自同一真实 transcript，因屏宽分 ①/② 两屏逐行回放，不删改行、不改写结果；抽帧确认从判定 FAIL (exit 1) 到 `violations=12` 均显示、无越界；标题、矩阵、结尾明确 v0.1.0a3 / 39 tests。 |
| W7-A4 | 回归与版本 | `gate0/evidence/w7-unittest.txt` 干净捕获 unittest：`Ran 39 tests ... OK`（1.949 s）；W7 不改判定、schema、CLI 语义、测试逻辑及版本号；`examples/run_demo.py` 只改首行提示“真实 W1 快照”→“真实取证快照”。 |
| W7-A5 | 文档与统一话题 | 新增 [`docs/w7-final-demo-2026-12-25.md`](w7-final-demo-2026-12-25.md)，重写 [`demo/README.md`](../demo/README.md) 为 W7 当前视频说明并保留 `#嘉立创EDA AI生态热身赛`；根 README、验收表同步 W7 状态；视频未上传到站外，未宣称最终官网提交完成。 |

W7 的边界：视频是真实输出回放，不是实时录屏，也没有新 EDA 写入或新电气结论；仍只覆盖单页 JLCEDA 网表 + 官方 WIRE 组的最小垂直切片，不含 PCB/DRC、SPICE、BOM 制造、真实器件签核或多模型/多厂商实测。W4 的 12 条 AC-02 违例仍为实测，W5 的错单位与缺目标字段仍是独立真实异常证据；本阶段不更改 W0–W6 的结论。

## W8 契约护栏验收（2026-12-25，v0.1.0a4，判定语义不变）

W8 修复 `0.1.0a3` 的契约校验缺口：未知字段此前被静默忽略，`constraints` 缺省为 `[]`，因此顶层或约束内拼错一个字段名就可能少跑约束却仍给 PASS。先用隔离 detached worktree（`b1d6e8f`）重现旧行为：同组 W4 真实快照配 `constrains` 拼写错误契约，旧 a3 **PASS / 0、constraints=0**（[`w8-baseline-a3-typo-accepted.json`](../gate0/evidence/w8-baseline-a3-typo-accepted.json)）；当前 a4 同一 fixture 为 **ERROR / 3，无 verdict**。详见 [`W8 契约护栏记录`](w8-contract-guard-2026-12-25.md)。

| 编号 | 输入 / 场景 | 当前 a4 实测结果 |
|---|---|---|
| W8-A1 | 合法样例契约 + 真实 W4 改后快照 | **PASS / 0**，violations=0、missing_evidence=0；[`w8-golden-ac01-pass.json`](../gate0/evidence/w8-golden-ac01-pass.json) |
| W8-A2 | 合法样例契约 + 真实 W1/W4 误接线快照 | **FAIL / 1**，violations=12、missing=0，与原判定一致；[`w8-golden-ac02-fail.json`](../gate0/evidence/w8-golden-ac02-fail.json) |
| W8-A3 | 顶层 `constrains`（拼写错误，原 constraints 消失） | **ERROR / 3**，`gbyz.error.v0`、error.kind=contract，错误消息点名 `constrains`，stdout 无 verdict；旧 a3 同 fixture 误给 PASS（W8-A10）。 |
| W8-A4 | target 内未知键 `ref_typo` | **ERROR / 3**，点名 `targets[0] ... ref_typo`，无 verdict。 |
| W8-A5 | constraint 内未知键 `range_typo` | **ERROR / 3**，点名 `constraints[0] ... range_typo`，无 verdict。 |
| W8-A6 | 删除 `constraints` 键 | **ERROR / 3**，提示「契约缺少 constraints；没有约束也必须显式写 []」，无 verdict。 |
| W8-A7 | `description` 非字符串（数组） | **ERROR / 3**，提示「契约 description 必须是字符串」，无 verdict。 |
| W8-A8 | 显式 `constraints: []` 的合法最小契约 | **PASS / 0**，constraints=0 条；不把显式空约束误判成笔误。 |
| W8-A9 | 合约规范化后再次校验 | `validate_contract(validate_contract(raw)) == validate_contract(raw)`；不再把派生 min/max/unit 写回规范化契约。 |
| W8-A10 | 历史基线：隔离 worktree a3 + typo 契约 | 旧行为 **PASS / 0、constraints=0**，仅作反证归档。 |

W8 的边界：这是对契约作者输入的 fail-closed 收紧，不改变合法样例的 verdict；不检查契约引用的位号/字段是否存在、数值是否符合器件规格或物理意义（仍由原证据/缺证与判定规则处理）。未改快照 schema、CLI verdict/退出码语义、MCP 或演示视频，无新增 EDA 写入或电气结论。W7 视频是 a3 录制，W8 未重录，不把视频说成 a4。汇总与哈希见 [`w8-manifest.json`](../gate0/evidence/w8-manifest.json)，43 个通过日志见 [`w8-unittest.txt`](../gate0/evidence/w8-unittest.txt)；文件均在 `gate0/w8_probes/` 与 `gate0/evidence/w8-*`。

## W9 可执行验收矩阵（2026-12-25，v0.1.0a4，核心判定未改）

W9 把分散在 W1–W8 的真实快照、真实异常快照与 W8 契约负例收拢为一条命令：`python examples/run_acceptance_matrix.py`。运行器逐条启动真实 `gbyz verify` 子进程并校验退出码、JSON verdict、summary 计数或结构化错误；不新建快照、无 EDA 写入、不改核心代码/版本。详见 [`W9 验收矩阵记录`](w9-acceptance-matrix-2026-12-25.md)。

| 编号 | 用例 | 当前 a4 实测结果 |
|---|---|---|
| W9-M01 | 真实 W4 改值前/后 + 合法样例契约 | PASS / 0，违例 0、缺证 0 |
| W9-M02 | 真实 W4 误接线快照 | FAIL / 1，12 条违例（10 unexpected_change + 2 net_membership_changed） |
| W9-M03 | 真实 W4 多余导线快照 | FAIL / 1，2 条 wire 违例 |
| W9-M04 | 真实 W4 重开快照 | PASS / 0，与 M01 一致 |
| W9-M05 | 真实 W5 错单位 `20 kF` | FAIL / 1，violations=1、missing_evidence=1 |
| W9-M06 | 真实 W5 官方 remove R1 后缺目标字段 | UNVERIFIED / 2，violations=0、missing_evidence=2 |
| W9-M07 | 真实 W1 CLI 超时旧快照 | UNVERIFIED / 2，violations=0、missing_evidence=5 |
| W9-M08 | W8 顶层 `constrains` 拼错 | ERROR / 3，error.kind=contract，无 verdict，点名 `constrains` |
| W9-M09 | W8 target 未知键 `ref_typo` | ERROR / 3，无 verdict，点名 `targets[0]` |
| W9-M10 | W8 constraint 未知键 `range_typo` | ERROR / 3，无 verdict，点名 `constraints[0]` |
| W9-M11 | W8 缺 `constraints` 键 | ERROR / 3，无 verdict，消息含「缺少 constraints」 |
| W9-M12 | W8 `description` 为数组 | ERROR / 3，无 verdict，消息含 `description` |
| W9-M13 | W8 显式 `constraints: []` + 真实改值 | PASS / 0，constraints=0 |
| W9-M14 | 输入错误：契约文件不存在 | ERROR / 3，无 verdict，消息含「无法读取契约」，error.kind=contract |

实测：运行 14/14 全过（[`w9-acceptance-matrix.txt`](../gate0/evidence/w9-acceptance-matrix.txt) / [`.json`](../gate0/evidence/w9-acceptance-matrix.json)）；新增 3 个测试后完整 unittest **46 个通过**（[`w9-unittest.txt`](../gate0/evidence/w9-unittest.txt)）；`run_demo.py` 与 `run_mcp_smoke.py` 仍 exit 0。矩阵只复验已有证据与 W8 负例，不新增 EDA 写入或电气结论；M08–M14 是契约/输入错误 fixture，不冒充 EDA 实测；仍未接入模型、多厂商、PCB/DRC、SPICE、BOM 制造或真实器件签核，官方提交仍由负责人完成。文件清单与哈希见 [`w9-manifest.json`](../gate0/evidence/w9-manifest.json)。

## W10 契约算术边界（2026-12-25，v0.1.0a5，只修异常归类）

W10 针对约束表达式的一个求值缺口：`expr: "vin ** 0.5"` 配 `inputs: {"vin": "-1 V"}` 语法合法、字段校验通过，但结果不是实数。旧 `0.1.0a4`（提交 `c8e8ef2`）在 `math.isfinite(complex)` 处抛 `TypeError: must be real number, not complex`，CLI 将其包装为 `error.kind=internal` / exit 3；现在 `verify._apply_bin` 明确把 complex 转成 `ValueError("乘方结果为非实数（负数不能取非整数次幂）")`，进入既有的约束求值缺证分支。详见 [`W10 契约算术边界记录`](w10-arithmetic-boundary-2026-12-25.md)。

| 编号 | 输入 / 场景 | 实测结果（v0.1.0a5，真实 W4 before/after 快照） |
|---|---|---|
| W10-A1 | `w10_probes/negative-fractional-power.contract.json`：`expr="vin ** 0.5"`, `inputs.vin="-1 V"` | **UNVERIFIED / 2**，`violations=0`、`missing_evidence=1`；constraint 消息「约束无法计算: 乘方结果为非实数（负数不能取非整数次幂）」；缺证路径 `constraint.vout_nominal.evaluation`；无 error envelope，stderr 空。见 [`w10-nonreal-power.json`](../gate0/evidence/w10-nonreal-power.json)。 |
| W10-A2 | `w10_probes/nonnegative-fractional-power.contract.json`：同式 `vin="4 V"`，range `["2 V","2 V"]` | **PASS / 0**，constraint PASS：`vout_nominal = 2 V 在 [2, 2] V 内（4 ** 0.5 = 2 V）`，missing 0。见 [`w10-valid-fractional-power.json`](../gate0/evidence/w10-valid-fractional-power.json)。 |
| W10-A3 | 修复前基线 `c8e8ef2` / `0.1.0a4` 对 W10-A1 fixture 的同一 CLI 调用 | exit **3**、`gbyz.error.v0`、`error.kind="internal"`、无 verdict；只作反证保留，不计作当前通过。见 [`baseline-negative-fractional-power.json`](../gate0/w10_probes/baseline-negative-fractional-power.json)。 |
| W10-A4 | 全量回归 | **49 个 unittest OK**（3.376 s，[`w10-unittest.txt`](../gate0/evidence/w10-unittest.txt)）；`run_demo.py` exit 0（`DEMO OK`）；`run_mcp_smoke.py` exit 0（`isError=false`）；W9 14 条验收矩阵重跑 **14/14 passed, 0 mismatch**（[`w10-acceptance-matrix.txt`](../gate0/evidence/w10-acceptance-matrix.txt)）；`gbyz --version` 输出 `0.1.0a5`。 |

W10 的边界：只处理此类“结果非实数”的约束求值缺口；不扩大算术语法，不改 `bad/unknown unit → UNVERIFIED`、W8 未知字段/缺 constraints → ERROR / 3 的护栏，不改合法 W4 PASS/FAIL 结果、快照 schema 或 MCP 协议。W9 的 `acceptance-matrix.v1.json` / `w9-manifest.json` 与 `version_tested=a4` 原样保留，W10 用新证据回归；没有新 EDA 写入或电气结论，W7 视频仍是 a3 录制而非 a5 新录。汇总与哈希见 [`w10-manifest.json`](../gate0/evidence/w10-manifest.json)。

## W11 提交前最终复验（2026-12-25，v0.1.0a5，仅核对不改代码）

W11 以公开 GitHub `main` 的 `6d7dd3e` 为代码验收对象，克隆到空的独立临时目录（`%TEMP%\gbyz-w11-cleanclone-6d7dd3e`），核对 HEAD 后在克隆里重新 editable 安装并运行。安装前全局环境仍指向旧 W6 临时克隆 `0.1.0a3`，不把该导入当证据；安装克隆后 import 才指向克隆内的 `src/gbyz/__init__.py` 与 `0.1.0a5`。验完克隆 `git status` 仍干净，本机全局安装已恢复到主工作区的 `0.1.0a5`。完整清单与官方要求对照见 [`SUBMISSION_CHECKLIST.md`](../SUBMISSION_CHECKLIST.md)。

| 编号 | 核对项 | 实测结果 |
|---|---|---|
| W11-A1 | 远端 `main` 与克隆 HEAD | 均为 `6d7dd3e4c071a96bbdd057daeabd4a4d2f03cb59`；`git status --short --branch` = `## main...origin/main` |
| W11-A2 | 干净克隆按 README editable 安装 | Python 3.11.2 / pip 22.3.1，`pip install -e . --no-build-isolation` 退出 0；import 指向克隆内 0.1.0a5 |
| W11-A3 | 全量回归 | **49 个 unittest OK（3.301 s）**；验收矩阵 **14/14**；`run_demo.py` exit 0 `[DEMO OK]`；`run_mcp_smoke.py` exit 0 `[MCP OK]`、`isError=false`；`gbyz --version` = `0.1.0a5`；验证后克隆工作区仍干净 |
| W11-A4 | 提交材料与链接 | README 与 demo/README 的统一话题各 1 次；Apache-2.0 LICENSE 存在；主审文档内部链接审计 missing=0；官方页面最终提交、站外视频发布/话题、报名审核与账户付款仍由本人确认，本轮未做 |

证据：[`w11-cleanclone.txt`](../gate0/evidence/w11-cleanclone.txt)、[`w11-cleanclone.json`](../gate0/evidence/w11-cleanclone.json)、[`w11-local-restore.txt`](../gate0/evidence/w11-local-restore.txt)、[`w11-link-audit.txt`](../gate0/evidence/w11-link-audit.txt)、[`w11-manifest.json`](../gate0/evidence/w11-manifest.json)。复验脚本是 [`capture_w11_cleanclone.py`](../gate0/w11_probes/capture_w11_cleanclone.py)。W11 只补复验证据与清单，没有新 EDA 写入、没有新电气结论、未改 `src/`、`tests/`、契约 schema、版本号或行为；W7 视频仍是 a3 录制，未冒充 a5 新录。

## W12 可选模型只读复核（2026-12-25，实验性，v0.1.0a5，核心未改）

W12 不属于参赛硬门槛，也不改 `src/gbyz/`、契约、快照、CLI verdict 或版本。模型不参与判定，只读取真实 `gbyz verify` JSON，并输出固定 schema 的只读复核。详见 [`W12 模型复核记录`](w12-model-review-2026-12-25.md)。

| 编号 | 探测 | 实测结果与边界 |
|---|---|---|
| W12-A1 | 输入准备 | `prepare` 实际跑四例 CLI；`expect` 不进入模型输入，`MISMATCH` 负例（把 FAIL 改成 PASS、给 ERROR 编造计数）能拒绝；`compact` 可输出 4 例或 `--case-id` 单例，供串行调用 |
| W12-A2 | `kimi-kpro / kimi-k3.1-pro` 的一份已保存响应 | 响应文件 1,227 B，SHA-256 `29ed4565…b8384ca`；本地 `validate` 四例字段/退出码/计数/错误类型 **4/4 精确匹配**，结果见 [`kimi-kpro-review-result.json`](../gate0/w12_probes/kimi-kpro-review-result.json)。该次子代理最终向宿主报 429；因此不将它计作稳定接入或兼容认证 |
| W12-A3 | 其他请求 | `moonshotai-cn / kimi-k3.1-pro` 的两次子代理尝试、切换通道后的 `kimi-single-r01` 单例尝试均返回 429 且无响应文件；首轮失败诊断见 [`w12-kimi-rate-limit.json`](../gate0/evidence/w12-kimi-rate-limit.json)。不再为额度消耗重试，其他厂商未调用 |
| W12-A4 | 本地回归 | W12 工作区全量 **54 个 unittest OK（4.569 s）**（W11 基线 49 + 5 个模型复核护栏）；W9 矩阵仍 14/14，demo/MCP smoke 退出 0。源版本仍是 `0.1.0a5`；W11 干净克隆的 49 个结果保留为历史，不混写 |

W12 的结论边界：成功证据仅限一份实际落盘的响应内容与冻结预期匹配；该次调用通道同时报 429，不证明稳定完成，更不证明其他模型或厂商兼容。工具生态参赛核心仍是确定性的 `gbyz` 验收。
