# 改必有证 · 验收报告

**判定：UNVERIFIED** ｜ 退出码：2 ｜ 契约：`gate0-ac01-r1-10k-to-20k`

> 没有确认的违例，但缺少 4 项证据：只能判 UNVERIFIED，不能判 PASS。

## 目标变化

- **UNVERIFIED** `R1.value`：`10k` → `None`；期望 `10k` → `20k`。目标字段在快照中缺失

## 约束复算

- **UNVERIFIED** `vout_nominal`：缺少可换算变量: R1, R2

## 违例（需要先处理）

- 无。

## 缺失证据（不得据此判 PASS）

- **after** `$response.ok`：CLI 未返回成功回执: REQUEST_TIMEOUT: request 'invoke' timed out after 300ms (budget 300ms; gave up waiting; the operation may still be running, and its result will be discarded)
- **after** `components.R1.props.Name`：缺少目标字段 R1.value
- **after** `constraint.vout_nominal.variable.R1`：约束 vout_nominal 的变量 R1 没有可换算的数值
- **after** `constraint.vout_nominal.variable.R2`：约束 vout_nominal 的变量 R2 没有可换算的数值

## 下一步核对

- 按 missing_evidence 的 path 补齐字段或输入后重跑；缺证不得判 PASS。

## 证据与复现

- 工具：`gbyz 0.1.0a1`
- before: `gate0\w1_probes\v1-before.snapshot.json`；2803 B；SHA-256 `551b94fe5fa686d546c971387d69ef880c2536b8bf41d63cb72d22758bec7311`
- after: `gate0\w1_probes\w1-ac04-timeout.snapshot.json`；345 B；SHA-256 `2975e7fe378ccd7a3f75cdc84d7ddda2f3ed653285a4b4ce3aae54f3040e3d44`
- contract: `examples\contracts\gate0-ac01.json`；799 B；SHA-256 `000813da8df01bd9dcbffe5a806e5b0ac2c3b09e9d42f5105d1cbec02e4c575c`

复现命令（在记录时的目录执行）：

```powershell
gbyz verify --before gate0\w1_probes\v1-before.snapshot.json --after gate0\w1_probes\w1-ac04-timeout.snapshot.json --contract examples\contracts\gate0-ac01.json --format md
```

## 汇总

targets=1, targets_failed=0, constraints=1, constraints_failed=0, unexpected_changes=0, missing_evidence=4, violations=0
