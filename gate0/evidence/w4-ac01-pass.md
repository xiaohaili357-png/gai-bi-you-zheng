# 改必有证 · 验收报告

**判定：PASS** ｜ 退出码：0 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 全部契约检查通过：无违例且无证据缺口。

## 目标变化

- **PASS** `R1.value`：`10k` → `20k`；期望 `10k` → `20k`。目标变化符合契约

## 约束复算

- **PASS** `vout_nominal`：vout_nominal = 4 V 在 [3.6, 4.4] V 内（12 * 10000 / (20000 + 10000) = 4 V）

## 违例（需要先处理）

- 无。

## 下一步核对

- 保留 before、after、契约文件和本次输出；本次 PASS 仅对这份契约的检查范围成立。

## 证据与复现

- 工具：`gbyz 0.1.0a3`
- before: `gate0/w4_probes/snapshots/before.snapshot.json`；4016 B；SHA-256 `b620b36199e3b991f60d5fc8e70199a1c76a6794282c855da3bed3955fedaac9`
- after: `gate0/w4_probes/snapshots/after-reopened.snapshot.json`；4016 B；SHA-256 `4d47b2955e471fd25331288f74f861c5f2ca830042565cd0e840ca9379e59527`
- contract: `examples/contracts/gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json --after gate0/w4_probes/snapshots/after-reopened.snapshot.json --contract examples/contracts/gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=0, violations=0
