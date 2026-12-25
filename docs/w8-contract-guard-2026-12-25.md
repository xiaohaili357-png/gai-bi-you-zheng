# W8 契约护栏：未知字段必须报错，不能悄悄变成 PASS

日期：2026-12-25 · 版本：`0.1.0a4`（W8 行为收紧）· 回归基线：`b1d6e8f`（`0.1.0a3`）

## 发现的问题

README 从 Gate 0 就写「契约护栏：限 `gbyz.contract.v0` 字段」，但 `0.1.0a3` 的
`validate_contract` 实际只读已知键，**静默忽略未知键**；并且 `constraints` 缺省为 `[]`。
所以把顶层 `constraints` 拼成 `constrains`、或在 target/constraint 里写错一个键名，验收器
不会报契约错误，而会在少校验一项或多项约束的情况下继续给 PASS。

在临时 detached worktree（提交 `b1d6e8f`）用同一组真实 W4 改前/改后快照与
`gate0/w8_probes/contracts/typo-top-constrains.json` 重现了旧行为：

- 退出码 **0**、`verdict=PASS`、`constraints=[]`、`summary.constraints=0`；
- 这正是「用户以为有条约束，其实一条都没跑」的假通过风险。
- 旧版原始输出留档：[`gate0/evidence/w8-baseline-a3-typo-accepted.json`](../gate0/evidence/w8-baseline-a3-typo-accepted.json)。
- 该观察仅为历史对照；旧代码与旧证据不改写。

## W8 的修改（只改契约校验与版本号）

| 修改 | 现行为 |
|---|---|
| 顶层/目标/约束逐层拒收未知字段 | `constrains`、`ref_typo`、`range_typo` 等立即 `ContractError`；错误消息列出未知字段与该层允许字段。 |
| `constraints` 必须显式存在 | 缺该键报错；确实没有约束时也必须显式写 `constraints: []`，该合法写法仍可 PASS（W8-A8）。 |
| `description` 必须是字符串 | 顶层或 constraint 的 description 若为数组/数值等，按契约错误拒绝。 |
| 不把派生值写回规范化契约 | 以前 `validate_contract` 返回的 constraint 里混入派生 `min/max/unit`，再校验会被自己拒收；现在只在 `verify` 内从 `range` 现算，`validate_contract` 幂等，返回结构只含 `gbyz.contract.v0` 的作者字段。 |
| 版本号 | `src/gbyz/__init__.py` 与 `pyproject.toml`：`0.1.0a3` → `0.1.0a4`。 |

修改文件：`src/gbyz/contract.py`、`src/gbyz/verify.py`、`src/gbyz/__init__.py`、`pyproject.toml`、`tests/test_verifier.py`；
新增本记录、`gate0/w8_probes/` 与 `gate0/evidence/w8-*`。**没有改** `snapshot` schema、CLI 判定语义、退出码、
MCP 协议或演示脚本的输出含义；没有新的 EDA 写入或电气结论。

## 实测证据（真实 W4 快照 + 当前 a4 源码）

复现入口：`python gate0/w8_probes/make_w8_evidence.py`（只读已保存快照，不调用 EDA）。

| 编号 | 输入 / 动作 | 实测结果 |
|---|---|---|
| W8-A1 | 合法样例契约 + 真实改后快照 | **PASS / 0**，violations=0，missing=0；[`w8-golden-ac01-pass.json`](../gate0/evidence/w8-golden-ac01-pass.json) |
| W8-A2 | 合法样例契约 + 真实误接线快照 | **FAIL / 1**，targets/constraints PASS 但仍有 **12 条违例**；[`w8-golden-ac02-fail.json`](../gate0/evidence/w8-golden-ac02-fail.json) |
| W8-A3 | 顶层把 constraints 拼成 `constrains` | **ERROR / 3**，`gbyz.error.v0`、`error.kind=contract`，消息点名 `constrains`，**无 verdict**；同输入在 a3 基线误给 PASS（W8-A10）。 |
| W8-A4 | target 内加未知键 `ref_typo` | **ERROR / 3**，点名 `targets[0] ... ref_typo`，无 verdict。 |
| W8-A5 | constraint 内加未知键 `range_typo` | **ERROR / 3**，点名 `constraints[0] ... range_typo`，无 verdict。 |
| W8-A6 | 删除 `constraints` | **ERROR / 3**，提示「契约缺少 constraints；没有约束也必须显式写 []」，无 verdict。 |
| W8-A7 | `description` 写成数组 | **ERROR / 3**，提示「契约 description 必须是字符串」，无 verdict。 |
| W8-A8 | 显式 `constraints: []` | **PASS / 0**，constraints 为 0 条；确有无约束的合法写法，不把空约束误报成笔误。 |
| W8-A9 | `validate_contract(validate_contract(raw))` | 两次结果相等（幂等），不再因派生字段自拒。 |
| W8-A10 | 隔离 worktree 中 a3 基线 + typo 契约 | **旧行为：PASS / 0，constraints=0**；仅作反证归档。 |

- 自动测试：`gate0/evidence/w8-unittest.txt`，**43 个全部通过**（W8 新增 4 个：三层未知字段、缺省/空约束、description 类型、CLI ERROR/3 不是 verdict）。
- 汇总：[`gate0/evidence/w8-manifest.json`](../gate0/evidence/w8-manifest.json)（版本、10 个 case、fixtures bytes/SHA-256、证据 bytes/SHA-256）。
- W8-A4～A7 的完整 structured error stdout 为 `gate0/evidence/w8-unknown-target-key.stdout.json` 等；stdout 中无 `verdict`，退出码固定 3。

## 边界

- 这是**契约作者输入**的 fail-closed 护栏收紧：在 `0.1.0a3` 下会被静默接受的有笔误/形状不合规的契约，现在直接报 ERROR。合法既有样例（`gate0-ac01.json`、W1 收紧验收带）的 PASS/FAIL 结果不变（W8-A1/A2）。
- 不验证契约引用的位号/字段是否真实存在、数值是否符合器件规格或物理意义；这些仍按原证据与缺证规则处理，不由 schema 层替代。
- 未改 W1–W7 所述证据、verdict 规则或 EDA 写入结论。
- W7 的 `demo/gbyz-v0.1.0a3-demo.mp4` 是 `0.1.0a3` 时录制的最终回放，W8 没有重录视频，也不把视频说成 a4。修订后的版本号只影响包元数据和 W8 文档；W8 新增证据均为本地契约层测试。
- 账户、付费与官网最终提交仍由用户本人操作；W8 不改任何报名或提交状态。
