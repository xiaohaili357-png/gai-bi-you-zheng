# 改必有证 · 验收报告

**判定：FAIL** ｜ 退出码：1 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 已确认 5 条违例：存在违例即判 FAIL，其他检查 PASS 不能覆盖。

## 目标变化

- **PASS** `R1.value`：`10k` → `20k`；期望 `10k` → `20k`。目标变化符合契约

## 约束复算

- **PASS** `vout_nominal`：vout_nominal = 4 V 在 [3.6, 4.4] V 内（12 * 10000 / (20000 + 10000) = 4 V）

## 违例（需要先处理）

- **unexpected_change** `components.R1.pins.2.net`：契约未允许的字段变化: components.R1.pins.2.net: "DIV_MID" -> "VIN"
- **unexpected_change** `components.R2.pins.1.net`：契约未允许的字段变化: components.R2.pins.1.net: "DIV_MID" -> "VIN"
- **unexpected_change** `components.TP1.pins.1.net`：契约未允许的字段变化: components.TP1.pins.1.net: "DIV_MID" -> "VIN"
- **net_membership_changed** `net.DIV_MID`：网络 DIV_MID 成员变化: 新增 无; 移除 ['R1.2', 'R2.1', 'TP1.1']
- **net_membership_changed** `net.VIN`：网络 VIN 成员变化: 新增 ['R1.2', 'R2.1', 'TP1.1']; 移除 无

## 下一步核对

- 按 diff.unexpected 的 path 逐条核对未允许的变化并回退；目标 PASS 不代表保护项通过。
- 按 net_membership_changes 核对受影响网络的 added/removed 成员，定位误接或断接。

## 证据与复现

- 工具：`gbyz 0.1.0a1`
- before: `gate0\w1_probes\v1-before.snapshot.json`；2803 B；SHA-256 `551b94fe5fa686d546c971387d69ef880c2536b8bf41d63cb72d22758bec7311`
- after: `gate0\w1_probes\w1-merge2-reopen.snapshot.json`；2791 B；SHA-256 `d8eb93be6c628ca7ba3e9d144d6e778853f0d8807d71881e08e38fe1999cae5a`
- contract: `examples\contracts\gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0\w1_probes\v1-before.snapshot.json --after gate0\w1_probes\w1-merge2-reopen.snapshot.json --contract examples\contracts\gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=3, missing_evidence=0, violations=5
