# 改必有证 · 验收报告

**判定：FAIL** ｜ 退出码：1 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 已确认 2 条违例：存在违例即判 FAIL，其他检查 PASS 不能覆盖。

## 目标变化

- **PASS** `R1.value`：`10k` → `20k`；期望 `10k` → `20k`。目标变化符合契约

## 约束复算

- **PASS** `vout_nominal`：vout_nominal = 4 V 在 [3.6, 4.4] V 内（12 * 10000 / (20000 + 10000) = 4 V）

## 违例（需要先处理）

- **unexpected_change** `wires.3b0e0350e63d3d4c.net`：契约未允许的字段变化: wires.3b0e0350e63d3d4c.net: <缺失> -> ""
- **unexpected_change** `wires.3b0e0350e63d3d4c.points`：契约未允许的字段变化: wires.3b0e0350e63d3d4c.points: <缺失> -> [[280, 500], [280, 440], [620, 500], [280, 500], [620, 270], [620, 500], [560, 270], [620, 270]]

## 下一步核对

- 按 diff.unexpected 的 path 逐条核对未允许的变化并回退；目标 PASS 不代表保护项通过。

## 证据与复现

- 工具：`gbyz 0.1.0a3`
- before: `gate0/w4_probes/snapshots/before.snapshot.json`；4016 B；SHA-256 `b620b36199e3b991f60d5fc8e70199a1c76a6794282c855da3bed3955fedaac9`
- after: `gate0/w4_probes/snapshots/extra-wire-after.snapshot.json`；4541 B；SHA-256 `037a4fa6dc69212a70fb53854ea08334ce5590535bd4452cb9017acefbecc07b`
- contract: `examples/contracts/gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json --after gate0/w4_probes/snapshots/extra-wire-after.snapshot.json --contract examples/contracts/gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=2, missing_evidence=0, violations=2
