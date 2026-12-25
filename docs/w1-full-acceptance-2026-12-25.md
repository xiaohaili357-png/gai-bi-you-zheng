# W1 补全：真实假回执、真实超时、约束失败与重跑一致

更新：2026-12-25。接续 [AC-02 真实误接线记录](w1-real-negative-2026-12-25.md)。本页只把实际执行过、留有原始输出的结果列为证据；合成测试另行列明。

## 0. 结论

| 编号 | 本次补齐的证据 | 实际结果 | 等级 |
|---|---|---|---|
| AC-03 | 在真实 EDA 副本上调用 `updateAttribute`，它返回 `ok:true`，但 R1 值仍旧 | `FAIL` / 退出 1；2 条 violation；重开快照与 before 字节一致 | 真实 EDA + 真实 CLI 往返 |
| AC-04 | 对真实 EDA 会话的延迟网表读取把 CLI 预算设为 300 ms，收到 `REQUEST_TIMEOUT` | `UNVERIFIED` / 退出 2；`missing_evidence=4`、`violations=0` | 真实 CLI 超时；缺字段/坏单位仍由单元测试覆盖 |
| AC-05 | 用真实改后快照（R1=20k）+ 故意收紧的测试验收带 `[3.0, 3.6] V` | `FAIL` / 退出 1；target PASS、constraint FAIL、value 4 V | 真实快照 + 测试夹具；**验收带不是工程规格** |
| AC-06 | 对真实 Gate 0 改前/改后快照连续运行两次，不改输入 | 两次退出 0、报告字节一致；SHA-256 `B3DB4B75…54C7` | 真实快照；乱序的补充证明仍是合成单测 |

W1 现在有闭环真实证据的是 AC-01（改值 PASS，Gate 0）、AC-02（误接线 FAIL）、AC-03（假回执 FAIL）、AC-04（CLI 超时 UNVERIFIED）。AC-05 使用真实改后数据与人为收紧的契约边界；不能称成一次独立的“真实工程越界事故”。AC-06 真实快照重跑一致。

## 1. AC-03：回执成功，但重读仍旧值

- 起点：从 `gate0/snapshots/v1-before` 复制到 `gate0/w1-ac03-false-receipt`；未改原 Gate 0 主工程。
- 官方 CLI 打开副本（会话 `46c36bb9-6122-4033-beb5-b17661a54cfd`，render 7），打开 P1；`projectId/parentProjectUuid=a4a1b6d70ba7c8e2c37335081152401c9ba5b73749595e20f3041e0428ccd1f1`，pageUuid `fc92117542867b7a`。
- 基线 `gate0/w1_probes/w1-ac03-before.snapshot.json`：R1 Name=`10k`、R2=`10k`、TP1=`V_HALF`；SHA-256 `D228F8102CA54E4D551507F70689F2963FAEF1905D432A51B90B5635E686C2C2`。
- 真实动作脚本 `gate0/w1_probes/ac03-update-attribute-noop.js`：取源 R1（primitiveId `94e89dd6ddbe3bd1`），调用官方 `SCH_SourcePrimitiveComponent.updateAttribute`，`key="Name"`、`valueVisible=false`；然后按文档等待 `sch_SourceDocument.waitForPersistReady` 与 `sch_Document.waitForAllDocsConsistent`，再等 2000 ms，重读源与 JLCEDA 网表。原始响应 `gate0/w1_probes/w1-ac03-action-response.json`。
- **回执**：`updateAttribute.ok=true`，`value={primitiveId:"94e89dd6ddbe3bd1", key:"Name"}`；`persist.ok=true`、`consistent.ok=true`。**重读**：`afterName=10k`，网表 `gge1.props.Name=10k`、`DeviceName=10k`。官方帮助对该 API 的语义是只改显示/位置，不修改业务属性值；因此这是合法的“回执 ok、但预期的值变化未发生”，不是 CLI 传输错误。
- `gate0/w1_probes/w1-ac03-after.snapshot.json` 与 before 字节一致。`gbyz verify --before …before.snapshot.json --after …after.snapshot.json --contract examples/contracts/gate0-ac01.json` 退出 **1**、`verdict=FAIL`：`target_not_met`（`components.R1.props.Name`，10k 未达到 20k）与 `constraint_failed`（`vout_nominal = 6 V` 不在 `[3.6,4.4] V`）；`unexpected_changes=0, missing_evidence=0, violations=2`。报告 `gate0/evidence/w1-ac03-noop-verify.json`（及 `.json.stdout`）。
- 关闭会话后用新会话（`4c6b35aa-a549-429d-b709-68c3b918b075`，render 9）重新打开同一副本；重读规范化快照 SHA-256 仍为 `D228…C2C2`，与 before 字节一致；再次 verify 同样 **FAIL / 退出 1**、summary 与 violations 相同。报告 `gate0/evidence/w1-ac03-noop-reopen-verify.json`。构建期间曾误开两个会话（46c… 与 541…），已用正确 `session close --session … --destroy true` 关闭后再重开；证据见 `w1-ac03-close*.json`。

## 2. AC-04：真实 CLI 超时，不能因“没看到错误”判通过

- 官方 `lceda-pro invoke --help`：`--timeout` 默认 60000 ms；到期返回错误，**代码不会中断，late result 被丢弃**。
- 探针 `gate0/w1_probes/ac04-delayed-read.js`：等 2000 ms 后调用 `eda.sch_Netlist.getNetlist("JLCEDA")`。在真实会话 `4c6b35aa…` 上以 `--timeout 300` 发起（外层 30 s 等进程结束），stdout `gate0/w1_probes/w1-ac04-timeout-response.json` 的原文为 `ok:false`，`error.code=REQUEST_TIMEOUT`，`executionState=UNKNOWN_OR_STILL_RUNNING`，message 写明 “request 'invoke' timed out after 300ms … result will be discarded”。
- 把该真实响应交给 `gbyz normalize` 得到 345 bytes 的 `gate0/w1_probes/w1-ac04-timeout.snapshot.json`：`components={}`，`gaps=[{path:"$response.ok", message:"CLI 未返回成功回执: REQUEST_TIMEOUT: request … timed out after 300ms …"}]`。本次同时修复 `snapshot.py`：CLI 响应没有 `logs` 时从 `error.code`/`error.message` 取原因；新增 1 条单测，测试总数 17。
- `gbyz verify --before w1-ac03-before.snapshot.json --after w1-ac04-timeout.snapshot.json --contract examples/contracts/gate0-ac01.json` 退出 **2**、`verdict=UNVERIFIED`：`targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=4, violations=0`。4 条缺失证据：`$response.ok`、`components.R1.props.Name`（R1.value 缺失）、constraint 的变量 R1/R2 无可换算数值。见 `gate0/evidence/w1-ac04-timeout-verify.json`。**没有确认违约，也没有足够证据，故不是 PASS。**
- 超时后等 3 s，同一会话仍 alive；成功重读得到 `gate0/w1_probes/w1-ac04-after-timeout.snapshot.json`，SHA-256 仍 `D228…C2C2`，与 before 相同。说明超时本身未改坏状态；但 timeout 这次读取的结果不可用于判定 PASS。

## 3. AC-05：目标改对了，约束不满足也整体 FAIL

- 输入：Gate 0 真实改前 `gate0/w1_probes/v1-before.snapshot.json`，真实改后（v2 final 重开）`gate0/probes/v2-final-netlist.json` 规范化所得 `gate0/w1_probes/w1-ac05-after.snapshot.json`（SHA-256 `6FE7E1E1…5A1A`，R1=20k、R2=10k）。
- 契约 `examples/contracts/w1-ac05-tight-bound.json`：目标仍 R1 10k→20k；约束 `vout_tight_acceptance_window = vin * R2 / (R1 + R2)`，`vin=12 V`，故意收紧的验收带 `[3.0, 3.6] V`。**这是测试夹具，不是器件/系统规格。**
- `gbyz verify … --contract examples/contracts/w1-ac05-tight-bound.json` 退出 **1**、`verdict=FAIL`：`targets_failed=0`（目标 PASS）、`constraints_failed=1`、`unexpected_changes=0`、`missing_evidence=0`、`violations=1`。唯一 violation 是 `constraint_failed`: `vout_tight_acceptance_window = 4 V 不在 [3, 3.6] V 内（12 * 10000 / (20000 + 10000) = 4 V）`。见 `gate0/evidence/w1-ac05-constraint-fail-verify.json`。

## 4. AC-06：相同真实输入重复运行，报告一致

对 `v1-before.snapshot.json` → `w1-ac05-after.snapshot.json` 使用 `gate0-ac01.json`（PASS 契约）连续运行两次 `--format json`，两次均退出 0；`gate0/w1_probes/w1-ac06-run1.json` 与 `w1-ac06-run2.json` 字节一致（SHA-256 均为 `B3DB4B759FDAE6DB0EFA87D491FD52FABF5B985C9938E3117B926F5C9A7A54C7`）。合成重排单测仍保留。判定输出不含时间戳/耗时等运行信息。

## 5. 复现入口与未覆盖

- 本次新增/使用的原始文件都在 `gate0/w1_probes/` 与 `gate0/evidence/`；失败探索（`w1-negative-short`、`w1-negative-merge`）不计入上述验收项。
- 回归：`python -m unittest discover -s tests -v` → **17 tests OK**。读取超时缺失路径有真实证据；**“官方快照中缺少某个目标字段/单位写错”仍是合成测试**，不冒充实机响应。AC-05 的验收带是人为收紧；真正的器件规格签核仍需外部依据。
- 主工程 `gate0/trial-divider-v2-final` 未在这些 W1 动作中被修改；所有写入只发生在各自试验副本。
