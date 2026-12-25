# 改必有证 · 验收报告

**判定：FAIL** ｜ 退出码：1 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 已确认 1 条违例：存在违例即判 FAIL，其他检查 PASS 不能覆盖。

## 目标变化

- **FAIL** `R1.value`：`10k` → `20 kF`；期望 `10k` → `20k`。改后值未达到契约 to

## 约束复算

- **UNVERIFIED** `vout_nominal`：缺少可换算变量: R1

## 违例（需要先处理）

- **target_not_met** `components.R1.props.Name`：R1.value 改后值 "20 kF" 未达到契约 to "20k"

## 缺失证据（不得据此判 PASS）

- **after** `constraint.vout_nominal.variable.R1`：约束 vout_nominal 的变量 R1 没有可换算的数值

## 下一步核对

- 核对目标字段的改后实际值；写入回执 ok:true 不等于值已生效，应以重读快照为准。
- 同时补齐 missing_evidence；已有违例时整体仍为 FAIL。

## 证据与复现

- 工具：`gbyz 0.1.0a3`
- before: `gate0\w4_probes\snapshots\before.snapshot.json`；4016 B；SHA-256 `b620b36199e3b991f60d5fc8e70199a1c76a6794282c855da3bed3955fedaac9`
- after: `gate0\w5_probes\bad-unit-after.snapshot.json`；4018 B；SHA-256 `1b6176a94649fb1f13703d4ed2360a2936cf184e11bd0a4224d630d15c15206a`
- contract: `examples\contracts\gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0\w4_probes\snapshots\before.snapshot.json --after gate0\w5_probes\bad-unit-after.snapshot.json --contract examples\contracts\gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=1, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=1, violations=1
