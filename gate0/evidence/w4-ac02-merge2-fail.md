# 改必有证 · 验收报告

**判定：FAIL** ｜ 退出码：1 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 已确认 12 条违例：存在违例即判 FAIL，其他检查 PASS 不能覆盖。

## 目标变化

- **PASS** `R1.value`：`10k` → `20k`；期望 `10k` → `20k`。目标变化符合契约

## 约束复算

- **PASS** `vout_nominal`：vout_nominal = 4 V 在 [3.6, 4.4] V 内（12 * 10000 / (20000 + 10000) = 4 V）

## 违例（需要先处理）

- **unexpected_change** `components.R1.pins.2.net`：契约未允许的字段变化: components.R1.pins.2.net: "DIV_MID" -> "VIN"
- **unexpected_change** `components.R2.pins.1.net`：契约未允许的字段变化: components.R2.pins.1.net: "DIV_MID" -> "VIN"
- **unexpected_change** `components.TP1.pins.1.net`：契约未允许的字段变化: components.TP1.pins.1.net: "DIV_MID" -> "VIN"
- **unexpected_change** `wires.0aad89813ca60f98.net`：契约未允许的字段变化: wires.0aad89813ca60f98.net: "DIV_MID" -> <缺失>
- **unexpected_change** `wires.0aad89813ca60f98.points`：契约未允许的字段变化: wires.0aad89813ca60f98.points: [[280, 180], [280, 220], [400, 220], [400, 270]] -> <缺失>
- **unexpected_change** `wires.265fdc6d1f17b3dd.points`：契约未允许的字段变化: wires.265fdc6d1f17b3dd.points: [[280, 360], [280, 440]] -> [[280, 360], [280, 440], [280, 500], [620, 500], [620, 270], [560, 270], [400, 270], [560, 270], [320, 270], [400, 270], [320, 360], [320, 270], [400, 220], [400, 270], [280, 220], [400, 220], [280, 180], [280, 220]]
- **unexpected_change** `wires.281d9fdc961eddfc.net`：契约未允许的字段变化: wires.281d9fdc961eddfc.net: "DIV_MID" -> <缺失>
- **unexpected_change** `wires.281d9fdc961eddfc.points`：契约未允许的字段变化: wires.281d9fdc961eddfc.points: [[400, 270], [560, 270]] -> <缺失>
- **unexpected_change** `wires.4da33ca0d1befc48.net`：契约未允许的字段变化: wires.4da33ca0d1befc48.net: "DIV_MID" -> <缺失>
- **unexpected_change** `wires.4da33ca0d1befc48.points`：契约未允许的字段变化: wires.4da33ca0d1befc48.points: [[320, 360], [320, 270], [400, 270]] -> <缺失>
- **net_membership_changed** `net.DIV_MID`：网络 DIV_MID 成员变化: 新增 无; 移除 ['R1.2', 'R2.1', 'TP1.1']
- **net_membership_changed** `net.VIN`：网络 VIN 成员变化: 新增 ['R1.2', 'R2.1', 'TP1.1']; 移除 无

## 下一步核对

- 按 diff.unexpected 的 path 逐条核对未允许的变化并回退；目标 PASS 不代表保护项通过。
- 按 net_membership_changes 核对受影响网络的 added/removed 成员，定位误接或断接。

## 证据与复现

- 工具：`gbyz 0.1.0a3`
- before: `gate0/w4_probes/snapshots/before.snapshot.json`；4016 B；SHA-256 `b620b36199e3b991f60d5fc8e70199a1c76a6794282c855da3bed3955fedaac9`
- after: `gate0/w4_probes/snapshots/merge2-after.snapshot.json`；4082 B；SHA-256 `769e8013af24c236f96332f256ab64b3e27b8992e8e5c896e57ce2637562b20f`
- contract: `examples/contracts/gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json --after gate0/w4_probes/snapshots/merge2-after.snapshot.json --contract examples/contracts/gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=10, missing_evidence=0, violations=12
