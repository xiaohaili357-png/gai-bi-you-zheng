# W10 契约算术边界：非实数乘方归为 UNVERIFIED 缺证（2026-12-25）

**版本：** `0.1.0a5`（基线/已发布 W9 为 `0.1.0a4`，提交 `c8e8ef2`）  
**范围：** 只修约束表达式的运行期异常归类；不改合法样例的 PASS/FAIL 判定、快照 schema、CLI 退出码约定或 MCP。没有新增 EDA 写入。

## 结论

一个**语法合法**的算术约束，如果代入契约声明的输入后得到**非实数**，应视为约束求值缺证，而不是工具内部错误。

例子：`expr: "vin ** 0.5"`，`inputs: {"vin": "-1 V"}`。Python 会返回复数 `complex`；旧 a4 在 `math.isfinite` 处抛 `TypeError: must be real number, not complex`，CLI 包装成 `error.kind=internal`（`gbyz.error.v0`，exit 3）。这不是 JSON/契约格式写错，也不是 EDA 证据缺失；但它使约束结果**无法求值为实数**，按本项目 fail-closed 语义应进 UNVERIFIED 缺证路径。

| 场景 | 旧 `0.1.0a4` / `c8e8ef2` | 新 `0.1.0a5` |
|---|---|---|
| `vin="-1 V"`, `expr="vin ** 0.5"` | exit **3**, `error.kind=internal`, `verdict` 不存在 | exit **2**, `verdict=UNVERIFIED`, `violations=0`, `missing_evidence=1`, 无 `error` envelope |
| `vin="4 V"`, `expr="vin ** 0.5"`, `range=["2 V","2 V"]` | PASS（未变） | exit **0**, `verdict=PASS`, constraint PASS，`4 ** 0.5 = 2 V` |
| 既有一致性：W1–W9 合法样例与异常 fixture | — | W9 验收矩阵 **14/14**；W10 全量 **49 个 unittest OK**；demo、MCP smoke 仍 exit 0 |

> 注：表中旧版本行为来自修复前在 `c8e8ef2` 的实测响应（见 `gate0/w10_probes/baseline-negative-fractional-power.json`）。不是推测。

## 根因与最小修复

`src/gbyz/verify.py` 的 `_apply_bin` 对 `ast.Pow` 原先直接 `return left**right`。当左操作数为负、指数为分数时得到 `complex`，随后 `math.isfinite(value)` 抛 `TypeError`。该异常不在 `verify_snapshots` 捕获的约束求值缺口分支中，冒泡到 CLI 后成为 `internal`。

修复：在乘方返回后检查 `isinstance(value, complex)`，若是则抛出 `ValueError("乘方结果为非实数（负数不能取非整数次幂）")`；已有的 `except (ZeroDivisionError, OverflowError, ValueError)` 将其转为该约束的求值缺口，并记录 `constraint.<id>.evaluation`。因此：**无已确认违例，但缺一条约束求值证据 → 整体 UNVERIFIED / 2**；不会显示 PASS，也不再把契约算术问题伪装为内部错误。

版本号：`pyproject.toml` 与 `src/gbyz/__init__.py` 升到 `0.1.0a5`。没有改变 `contract.py` 的字段白名单/ERROR 3 路径，不改 `schema` 或退出码含义。

## 可复现命令

在仓库根、已可编辑安装 `0.1.0a5` 的 PowerShell 中（只读既有 W4 真实快照）：

```powershell
python -X utf8 -m gbyz verify `
  --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after  gate0/w4_probes/snapshots/after.snapshot.json `
  --contract gate0/w10_probes/negative-fractional-power.contract.json `
  --format json
# 期望 exit 2，verdict UNVERIFIED，missing_evidence=1，violations=0，无 error

python -X utf8 -m gbyz verify `
  --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after  gate0/w4_probes/snapshots/after.snapshot.json `
  --contract gate0/w10_probes/nonnegative-fractional-power.contract.json `
  --format json
# 期望 exit 0，verdict PASS，constraint vout_nominal = 2 V，range [2 V,2 V]

python -X utf8 gate0/w10_probes/capture_w10.py   # 重建 W10 输出采集
```

注意：`capture_w10.py` 会重写两份 `gate0/w10_probes/*.contract.json` 与对应 W10 evidence；不改 EDA 工程。`w10-nonreal-power.json` / `w10-valid-fractional-power.json` 是 CLI envelope（`schema: gbyz.w10.capture.v0`，含 input contract 路径、exit_code、stderr、stdout）。

## 测试与证据入口

- 全量测试：`gate0/evidence/w10-unittest.txt`：`Ran 49 tests in 3.376s`, `OK`。新增 3 项：
  - `test_non_real_power_is_unverified_gap_not_internal_error`（核心：missing evidence 存在、violations=0）；
  - `test_non_negative_fractional_power_still_evaluates`（`4 ** 0.5 = 2` 正例）；
  - `test_cli_non_real_power_is_unverified_not_internal_error`（CLI JSON：exit 2、UNVERIFIED、无 error、stderr 空）。
- `gate0/evidence/w10-nonreal-power.json`（修复后 exit 2） 与 `gate0/w10_probes/baseline-negative-fractional-power.json`（修复前 exit 3, internal）构成前后对照。
- 回归：`w10-acceptance-matrix.txt` / `.json` → `MATRIX OK: 14/14 passed; 0 mismatch`（矩阵清单自身 `version_tested=a4` 是历史基线，如实保留）；`w10-run-demo.txt`（exit 0, `DEMO OK`）；`w10-mcp-smoke.txt`（exit 0, FAIL is valid tool result）；`w10-version.txt`（`0.1.0a5`）。
- 证据文件全部源自真实 Python 进程与当前 CLI；`W4` before/after 快照原样，无新 EDA 操作；W10 没有运行 W5 的写/删除探针。

## 明确边界

- 只处理“表达式语法合法且可解析，但代入值后结果非实数”的求值缺口；仍不证明约束的物理意义、器件规格或任何电气性能。
- 不改已知的 `bad/unknown unit → UNVERIFIED`、未知字段/缺 constraints → ERROR / 3 的 W8 护栏；也不扩大算术语言支持。
- 契约输入错误（语法/字段类型）是 ERROR / 3；输入证据缺失或约束无法求值才属于 UNVERIFIED / 2。两者在 stdout 结构与退出码上分开。
- 其余未实测的浮点异常组合仍只能由单测/后续探针覆盖，不能声称全部数列/单位异常已实测。

**关联：** `README.md`、`docs/acceptance.md` 的 W10 段；`gate0/evidence/w10-manifest.json`。  
**归档：** 阶段报告第 11 份（W10 契约算术边界）。
