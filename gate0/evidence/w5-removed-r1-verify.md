# 改必有证 · 验收报告

**判定：UNVERIFIED** ｜ 退出码：2 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 没有确认的违例，但缺少 2 项证据：只能判 UNVERIFIED，不能判 PASS。

## 目标变化

- **UNVERIFIED** `R1.value`：`10k` → `None`；期望 `10k` → `20k`。目标字段在快照中缺失

## 约束复算

- **UNVERIFIED** `vout_nominal`：缺少可换算变量: R1

## 违例（需要先处理）

- 无。

## 缺失证据（不得据此判 PASS）

- **after** `components.R1.props.Name`：缺少目标字段 R1.value
- **after** `constraint.vout_nominal.variable.R1`：约束 vout_nominal 的变量 R1 没有可换算的数值

## 下一步核对

- 按 missing_evidence 的 path 补齐字段或输入后重跑；缺证不得判 PASS。

## 证据与复现

- 工具：`gbyz 0.1.0a3`
- before: `gate0\w4_probes\snapshots\before.snapshot.json`；4016 B；SHA-256 `b620b36199e3b991f60d5fc8e70199a1c76a6794282c855da3bed3955fedaac9`
- after: `gate0\w5_probes\removed-r1-after.snapshot.json`；3122 B；SHA-256 `ae16b502eb9ec7ffa0817b3c7971bb1482d9e3d1f1f3f4fbe5a43fb72bfdc996`
- contract: `examples\contracts\gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0\w4_probes\snapshots\before.snapshot.json --after gate0\w5_probes\removed-r1-after.snapshot.json --contract examples\contracts\gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=2, violations=0
