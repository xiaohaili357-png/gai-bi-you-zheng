# W9 可执行验收矩阵（2026-12-25，v0.1.0a4，核心判定未改）

## 一句话

把此前分散在 W1–W8 文档里的真实快照、真实异常快照和 W8 契约负例收拢为 **14 条可一键复跑的用例**：`python examples/run_acceptance_matrix.py`。它调用当前仓库的真实 `gbyz verify` CLI，逐项核对退出码、verdict、summary 计数或 `gbyz.error.v0` 结构；没有新建快照、没有 EDA 写入、没有改判定。

## 为什么做

- 43 个 unittest 证明内部逻辑；但外部复核者还须翻 W4/W5/W8 的记录并拼命令才能看完整证据面。
- 矩阵把这些既有证据变成一条命令：**PASS 3 条、FAIL 3 条、UNVERIFIED 2 条、ERROR 6 条**，14/14。
- 验收入口与单元测试分离：矩阵用真实 CLI 的退出码和 stdout JSON；测试只做静态 manifest 检查、篡改期望检查和一次完整矩阵运行（新增 3 个测试，43→46）。

## 文件

| 文件 | 作用 |
|---|---|
| `examples/acceptance-matrix.v1.json` | 矩阵声明；每条含 before/after/contract 相对路径、期望退出码、verdict 或 error_kind、summary 子集 |
| `examples/run_acceptance_matrix.py` | 执行器；每条独立子进程调用 `python -m gbyz verify ... --format json`，打印 `[OK]` 与 `MATRIX OK: 14/14 passed; 0 mismatch`；`--out` 可写机器可读结果 JSON |
| `tests/test_acceptance_matrix.py` | 3 个新测试：manifest 完整且覆盖全部 verdict；期望校验器拒绝篡改；完整矩阵全过且输出结果一致 |
| `gate0/evidence/w9-acceptance-matrix.txt` | 本次实际运行的终端文字输出（UTF-8） |
| `gate0/evidence/w9-acceptance-matrix.json` | 本次实际运行的机器可读结果（14 条 status=OK、observed 摘要） |
| `gate0/evidence/w9-unittest.txt` | `python -m unittest discover -s tests -v` 的完整 stderr 日志：**Ran 46 tests in 3.510s — OK** |
| `gate0/evidence/w9-manifest.json` | 本阶段文件字节数与 SHA-256 |

## 14 条用例

| 编号 | 来源 | 场景 | 实际结果（当前 a4） |
|---|---|---|---|
| M01 | 真实 W4 快照 + 合法样例契约 | 真实改值 10k→20k | PASS / 0，targets 1、constraints 1、违例 0、缺证 0 |
| M02 | 真实 W4 快照 | 真实误接线 `DIV_MID` 并入 `VIN` | FAIL / 1，12 条违例（10 unexpected_change + 2 net_membership_changed），缺证 0 |
| M03 | 真实 W4 快照 | 多余 WIRE 组，四个引脚网不变 | FAIL / 1，2 条违例（`wires.…`），缺证 0 |
| M04 | 真实 W4 重开快照 | 关闭重开后 AC-01 | PASS / 0，与 M01 一致 |
| M05 | 真实 W5 异常快照 | 错单位 `20 kF` | FAIL / 1，violations=1、missing_evidence=1、targets_failed=1 |
| M06 | 真实 W5 异常快照 | 官方 remove R1 后目标字段缺失 | UNVERIFIED / 2，violations=0、missing_evidence=2 |
| M07 | 真实 W1 超时快照 | AC-04 CLI 超时旧快照（缺 wires 等） | UNVERIFIED / 2，missing_evidence=5、violations=0 |
| M08 | W8 契约负例 fixture | 顶层 `constrains` 拼错 | ERROR / 3，`gbyz.error.v0`，error.kind=contract，无 verdict，消息点名 `constrains` |
| M09 | W8 契约负例 fixture | target 未知键 `ref_typo` | ERROR / 3，无 verdict，点名 `targets[0]` 与 `ref_typo` |
| M10 | W8 契约负例 fixture | constraint 未知键 `range_typo` | ERROR / 3，无 verdict，点名 `constraints[0]` 与 `range_typo` |
| M11 | W8 契约负例 fixture | 缺 `constraints` 键 | ERROR / 3，无 verdict，消息含「缺少 constraints」 |
| M12 | W8 契约负例 fixture | `description` 为数组 | ERROR / 3，无 verdict，点名 `description` |
| M13 | W8 显式空约束合法契约 | `constraints: []` + 真实改值 | PASS / 0，constraints=0 |
| M14 | 输入错误路径 | 契约文件不存在 | ERROR / 3，无 verdict，消息含「无法读取契约」，error.kind=contract |

## 实测证据

- 运行：`python examples/run_acceptance_matrix.py --out gate0/evidence/w9-acceptance-matrix.json`，退出 0；逐行 `[OK]`，末行 **`MATRIX OK: 14/14 passed; 0 mismatch`**。
- 回归：`python examples/run_demo.py` 退出 0，仍是 3 个真实工程判定 + 1 个契约错误；`python examples/run_mcp_smoke.py` 退出 0，AC-02 MCP `violations=12`、`isError=false`；完整 unittest **46 个通过**（3.510 s）。
- 核对：运行器不仅看退出码，也核对 JSON 内 `exit_code`/`verdict` 与 summary 字段；ERROR 路径要求 `ok=false`、正确 `error.kind`、无 `verdict`。M14 的缺失契约是故意保留的负例，其余 before/after/contract 文件都在仓库中。
- 未修改 `src/gbyz/`、快照 schema、版本号、CLI/MCP 行为或旧证据；版本仍 `0.1.0a4`。W7 视频是 a3 录制、W8/W9 未重录，不称其为 a4 新录。

## 边界

1. 这是对已完成证据的**可重复验收入口**，不是新的 EDA 实验，也不产生新的电气结论。
2. M08–M14 是 W8 契约负例/输入错误 fixture，不冒充 EDA 实测；M01–M07 复用既有真实快照与判定证据，其中 M07 是 W1 的超时快照按当前 a4 重放（会因旧快照缺 `wires` 另外计入缺证）。
3. 没有覆盖所有可能的错误契约形状；矩阵是固定 14 条回归，不替代 46 个单元/真实证据测试，也不把「测试全过」写成实际硬件验证。
4. 仍未接入模型、多厂商，未做 PCB/DRC、SPICE、BOM 制造或真实器件签核；官方最终提交、视频站外发布/话题、账号与付款仍由负责人操作。

## 复现

```powershell
cd C:\Users\31858\Desktop\jialichuangdasai\gai-bi-you-zheng
$env:PYTHONPATH = "$PWD\src"
python examples/run_acceptance_matrix.py
python examples/run_acceptance_matrix.py --out gate0/evidence/w9-acceptance-matrix.json
python -m unittest discover -s tests -v
```

预期：矩阵 14/14、末行 `MATRIX OK`；unittest `Ran 46 tests ... OK`。
