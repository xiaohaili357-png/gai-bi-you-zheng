# v0.1 验收表（Gate 0 已签核；AC-01 真实 PASS、AC-02 真实 FAIL 已补齐）

> 更新：2026-12-25。**AC-01 已在真实 Gate 0 官方快照上通过；AC-02 已有真实 EDA 误接线负例并判 FAIL；AC-03～AC-06 仍只在合成/隔离测试中通过。** 合成负例不等于真实 EDA 端到端验收。
>
> 证据：[`gbyz-ac01-result.json`](../gate0/evidence/gbyz-ac01-result.json)、[`gbyz-ac01-report.txt`](../gate0/evidence/gbyz-ac01-report.txt)、[`test_verifier.py`](../tests/test_verifier.py)、[Gate 0 手工取证结果](gate0-result-2026-12-24.md)、[Gate 0 格式修补记录](gate0-format-remediation-2026-12-24.md)、[W1 真实负例记录](w1-real-negative-2026-12-25.md)。v1 的官方 `format validate` 原报 1 error / 1 warning / 1 info，已通过只修两处格式的候选 v2 解除（严格模式退出 0，0 error / 0 warning，余 1 条 info）。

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
| AC-03 | invoke 返回 ok:true，但按官方要求等待后重读，R1 还是旧值 | `FAIL` / 退出 1 | 不能用回执当成功证据；报告写明重读仍缺目标变化；若根本读不到结果则归 AC-04 | 自动测试通过：**合成** after=before；判 `target_not_met` → FAIL；未真实制造回执/重读不一致 |
| AC-04 | 读取超时、快照缺失或所需字段/单位无法确定 | `UNVERIFIED` / 退出 2 | 报告指出缺的证据；不得因「没发现错误」就判 PASS | 自动测试通过（**合成**）：缺字段、未知单位、`ok:false` 超时响应均 UNVERIFIED，violations 为空 |
| AC-05 | R1 目标值确实改对了，但按契约公式复算，分压输出超出给定范围 | `FAIL` / 退出 1 | 目标改变项存在，但约束不满足；整体仍为 FAIL，并展示代入值与计算过程 | 自动测试通过：真实 after 快照 + **合成**收紧范围 [4.5,5.5] V；target PASS、constraint FAIL，value 4 V；报告含 `substitution` |
| AC-06 | 将同样的输入重新排序或重复运行两次 | 判定一致 | 规范化差异与判定相同；只有时间、耗时等运行信息可变 | 自动测试通过（合成重排/重复）：结果按 sort_keys 序列化后完全一致；真实重开快照的源/网表与改后一致 |

活动规则至少要求 3 个可运行测试案例。当前可重复运行的自动测试共 16 个（见 `python -m unittest discover -s tests -v`）；其中 AC-01 是 Gate 0 真实数据，AC-02 另有 W1 真实 EDA 负例（独立于合成测试）。真实场景的 AC-03、AC-04 仍待补，不能拿合成测试冒充它们。

## v0.1 完成定义（DoD）

- [ ] 公开仓库可从干净目录克隆，按 README 安装并运行成功；每个案例有明确命令与预期结果。
- [ ] 在真实新建的 `.eprj3` 工程上，用官方 CLI 完成 AC-01～AC-04，实际判定与退出码符合预期。— AC-01 真实 PASS、AC-02 真实 FAIL 已补齐；AC-03、AC-04 仍待真实复现。
- [x] 证据不足、读取超时、字段未知时绝不输出 PASS；输入错误不被混同为设计 PASS/FAIL。— 由自动测试覆盖（合成）。
- [ ] 报告中的差异、复算数值和命令可被第三人重做；原始快照与日志保留且能对应到代码版本。— 已有原始证据，尚未做干净克隆复跑。
- [ ] 同一规范输入重复运行得到相同差异与判定；所有示例来自真实运行，没有写死输出冒充结果。— 自动测试覆盖确定性；真实 AC-02 关闭重开后结果一致，但其余负例仍为合成数据。
- [ ] README 明确写出已实现功能、限制、未完成项；演示视频只展示实际跑通的范围。— 尚无演示视频。

## 当前未解决

1. 客户端 `format validate` 对 v1 的原始输出曾报 `REF_DANGLING`、`COMPANION_MISSING`、`REF_UNVERIFIABLE`；已由候选 v2 解除（1 info `REF_UNVERIFIABLE` 仍为跨文件提示），上游生成器缺陷未修，v1 保留作失败基线；见 [格式修补记录](gate0-format-remediation-2026-12-24.md)。
2. AC-01 真实 PASS、AC-02 真实 FAIL 已补齐（见 [W1 真实负例记录](w1-real-negative-2026-12-25.md)）；AC-03 的真实回执成功但重读不一致、AC-04 的真实读取超时/缺证、AC-05 的真实约束越界仍待真实复现。
3. 干净目录重新克隆→安装→运行、演示视频、MCP/Agent Skill 封装、可选模型接入均未完成。
