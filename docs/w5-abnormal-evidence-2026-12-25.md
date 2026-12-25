# W5：真实异常响应取证——错单位不是 PASS，缺目标字段不是 PASS

日期：2026-12-25　｜　版本：`0.1.0a3`　｜　性质：真实异常输入取证；判定代码和退出码不变

## 为什么需要 W5

W1 之后，AC-01～AC-04 已有真实 EDA/CLI 证据，但验收表的「缺字段/错单位」分支仍只由合成单测覆盖。W5 在一次性副本上通过官方编辑器 API 取得两类真实异常输出，仍用当前 `0.1.0a3` 的 `gbyz verify` 原逻辑重读、归一化、判定。没有为了让样例通过而放宽/收紧任何代码。

两例都以 `gate0/w4_probes/snapshots/before.snapshot.json` 为 before、`examples/contracts/gate0-ac01.json` 为契约（R1.value 10k→20k，vout_nominal 在 [3.6,4.4] V）。输出快照都含官方 WIRE 组，避免触发 W4 的 `$wires` 缺证。

## 1. 真实错单位：目标确认不符 → 整体 FAIL / 1

- 一次性副本：`gate0/w5-bad-unit`（由 Gate 0 v2 候选复制，不改主工程）。
- 脚本 `gate0/w5_probes/set-r1-invalid-unit.js` 用官方
  `eda.sch_SourcePrimitiveComponent.update` 把 R1 的 `Name` 20k 改成容量单位 `20 kF`，
  其余业务属性原样保留；等待 `waitForPersistReady` 与 `waitForAllDocsConsistency` 后等 2 秒，
  官方源对象和 JLCEDA 网表都读回 `Name = "20 kF"`，5 个 WIRE 组不变。
- 原始响应：`gate0/w5_probes/bad-unit-update-response.json`。
  归一化结果：`gate0/w5_probes/bad-unit-after.snapshot.json`
  （4018 B，SHA-256 `1b6176a94649fb1f13703d4ed2360a2936cf184e11bd0a4224d630d15c15206a`）。
- `gbyz verify`：**FAIL / exit 1**。
  `targets=1, targets_failed=1, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=1, violations=1`。
  Target `R1.value` 的 after 为 `20 kF`，报 `target_not_met`（路径 `components.R1.props.Name`）；
  约束 `vout_nominal` 因 R1 的电容值不能换算成电阻，报 **UNVERIFIED** 缺 `constraint.vout_nominal.variable.R1`。
  `20 kF` 是确凿的目标违例，按既有 precedence 规则整体是 FAIL；约束缺证不能覆盖已确认违约，也不影响「绝不 PASS」。
- 关闭会话重开后与上述快照一致，重跑仍 FAIL/1（`w5-bad-unit-reopen-verify.json`）。
- 报告：`gate0/evidence/w5-bad-unit-verify.{json,md,stdout}`、
  `w5-bad-unit-reopen-verify.{json,stdout}`。

## 2. 真实缺少目标字段：只剩缺证 → UNVERIFIED / 2

- 一次性副本：`gate0/w5-removed-r1`；脚本 `gate0/w5_probes/remove-r1.js`
  调用官方 `eda.sch_SourcePrimitiveComponent.remove({ projectId, schematicName, pageName,
  primitiveId, withWires:false })` 删除 R1。
- 回执成功；之后官方 `get({... designator:"R1"})` 返回
  `ok:false, code:"PRIMITIVE_NOT_FOUND"`，JLCEDA 网表只剩 R2、TP1；不凭空补 R1 的字段。
  原始响应：`gate0/w5_probes/removed-r1-response.json`。
  归一化：`gate0/w5_probes/removed-r1-after.snapshot.json`
  （3122 B，SHA-256 `ae16b502eb9ec7ffa0817b3c7971bb1482d9e3d1f1f3f4fbe5a43fb72bfdc996`）。
- `gbyz verify`：**UNVERIFIED / exit 2**。
  `targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=2, violations=0`。
  缺证包括 after `components.R1.props.Name`（缺少目标字段，target after=None）与
  after `constraint.vout_nominal.variable.R1`（R1 不可用于复算）。没有把已消失的目标字段当成 PASS。
- 关闭会话重开后快照一致，重跑仍 UNVERIFIED/2（`w5-removed-r1-reopen-verify.json`）。
- 报告：`gate0/evidence/w5-removed-r1-verify.{json,md,stdout}`、
  `w5-removed-r1-reopen-verify.{json,stdout}`。

## 不生效的尝试（保留，不计证据）

- `gate0/w5-missing-name`：在 update 的 `properties` 中省略 `Name`，
  官方 editor 补回了必需的显示属性；重读仍为 20k，不是缺字段。
- `gate0/w5-empty-props`：试 `properties:{}`（文档说传空对象清空业务属性），
  重读 `Name` 仍为 20k；同样没有造成缺失。
- 两项均保留原始 `*-update-response.json`，仅作失败排查记录，不写入 W5 验收计数。
  真实缺字段证据采用上节「官方 remove 后目标 R1 字段缺失」的完整闭环。

## 复跑（仓库根目录，0.1.0a3）

```powershell
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w5_probes/bad-unit-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md

gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w5_probes/removed-r1-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format json

python -m unittest discover -s tests -v
```

预期：第一条 `FAIL / exit 1`、targets_failed=1、missing_evidence=1；第二条
`UNVERIFIED / exit 2`、violations=0、missing_evidence=2；全部 **39 tests OK**
（原 36 项 + `tests/test_w5_real.py` 3 项）。

## 边界

- W5 不改判定算法，不改退出码 0/1/2/3，没有新增工具命令/接口；只增加真实异常证据和 3 个回归测试。
- 全部写入只发生在 `gate0/w5-*` 一次性副本上；`gate0/trial-divider-v1`、`trial-divider-v2-candidate`
  与前序 W0–W4 原始证据未改。版本保持 `0.1.0a3`。
- 仍是单页 JLCEDA 网表 + 官方 WIRE 组的最小垂直切片，不含 PCB/DRC、仿真、器件规格签核、多模型接入等。
- 参考：[`W4 导线证据记录`](w4-wire-evidence-2026-12-25.md)、[`验收表`](acceptance.md)。
