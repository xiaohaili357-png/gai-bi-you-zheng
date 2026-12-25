# W4：把导线证据纳入验收，堵住「多拉一根线仍 PASS」的盲区

日期：2026-12-25　｜　版本：`0.1.0a3`　｜　性质：判定输入的证据扩展（不是新的 EDA 写入实验）

## 为什么必须补

W1 留下了一条真实的额外走线样本：`gate0/w1_probes/w1-merge-after.snapshot.json` 对应的
`gate0/w1_notes/wire-get.json` / `gate0/w4_probes/wires-merge.json` 有 **6 个 WIRE 组**，
其中新组 `3b0e0350e63d3d4c` 的 `net` 为空。四个引脚的网络仍然和基线完全一样
（R1.1=VIN、R1.2=DIV_MID、R2.1=DIV_MID、R2.2=GND、TP1.1=DIV_MID），因此旧版只比较
`components` 的验收器会给 **PASS**，把未授权的多余走线放过去。

这不是假设：用 Git 提交 `d985ed0`（0.1.0a2）的旧代码，对同一对 W4 前置/额外导线快照
实际运行得到 `PASS / exit 0`，见 `gate0/evidence/w4-old-a2-extra-wire-false-pass.json`。
W4 新代码对同一输入判 `FAIL / exit 1`，2 条违例都指向新增导线
（`wires.3b0e0350e63d3d4c.net`、`wires.3b0e0350e63d3d4c.points`）。
目标 R1 10k→20k 与约束复算仍为 PASS —— 保护项拦截不能被目标 PASS 覆盖。

## 改了什么

- 快照新增 `wires` 证据：由官方编辑器 API `eda.sch_PrimitiveWire.getAll()` 的响应规范化，
  每个 WIRE 组保留 `id`、`net`、`points`。`points` 只去掉相邻重复点，验证数值有限；
  WIRE 组 ID 本身参与比较，所以增、删、改几何或 net 都会成为 `unexpected_change`。
  颜色/线宽等样式字段不入判定。
- `gbyz normalize` 新增可选 `--wires <getAll响应.json>`；`gbyz verify` 对缺少 `wires`
  的快照报缺证 `$wires`，整单判 **UNVERIFIED / exit 2**，不再默认「没有导线」。
  导线 API 失败也会留下 `$wires.ok` gap 并保持 UNVERIFIED。
- 版本 `0.1.0a3`。**兼容性变化**：旧的不带 `wires` 的快照（W0–W3 历史证据）保留原样，
  但交给 a3 验收器时会缺证；要按当前版本复跑，使用
  `gate0/w4_probes/snapshots/*.snapshot.json`（从旧快照 + 真导线响应生成的新文件）。
- 测试 30→36：更新既有测试到 W4 快照，并新增 6 项导线/缺证/API 失败/规范化/CLI `--wires` 测试。

## 真实导线证据从哪来

W4 没有改任何 EDA 工程。用 W1 留下、仍可复制的工程与真实会话读取：

| W4 输入 | 来源 | 导线组数 |
|---|---|---:|
| `wires-ac03.json` | W1 改值后状态（AC-03 假回执的 before） | 5 |
| `wires-after.json` | `gate0/trial-divider-v1` 改值后 | 5 |
| `wires-merge2.json` | `gate0/w1-negative-merge2` 误合并后 | 2 |
| `wires-merge.json` | `gate0/w1-negative-merge` 多余导线状态 | 6 |

采集脚本 `gate0/w4_probes/read-wires.js` 调用
`eda.sch_PrimitiveWire.getAll()`，只读取 `getState_PrimitiveId()`、`getState_Net()`、
`getState_Line()` 等；原始响应全部保存在 `gate0/w4_probes/wires-*.json`。
`gate0/w4_probes/build_wired_snapshots.py` 用新路径复现五个 W4 快照，不覆盖旧 W1 快照。

## 可复跑命令（仓库根目录，0.1.0a3）

```powershell
python -m pip install -e . --no-build-isolation
python -m unittest discover -s tests -v

python -m gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w4_probes/snapshots/after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md

# 目标与约束都 PASS，但新增导线仍使整体 FAIL / 1
python -m gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w4_probes/snapshots/extra-wire-after.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format md

# W1 旧快照没有 wires：不得当 PASS，而是 UNVERIFIED / 2
python -m gbyz verify --before gate0/w4_probes/snapshots/before.snapshot.json `
  --after gate0/w1_probes/w1-merge2-reopen.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format json
```

预期：第一条 `PASS/0`；第二条 `FAIL/1`、`unexpected_changes=2, violations=2, missing_evidence=0`；
第三条 `UNVERIFIED/2`、`missing_evidence=1`（`$wires`）、`violations=0`。
重跑 AC-02 真实误合并（W4 `merge2-after.snapshot.json`）仍为 `FAIL/1`：现在共有
**12 条违例 = 10 条 unexpected_change（3 条引脚 net + 7 条 wire 叶路径）+ 2 条 net_membership_changed**；
其中导线证据是新增的独立保护层。旧 W1 报告的 5 条是 0.1.0a2 的历史记录，不覆盖它。

## 回归与证据

- `python -m unittest discover -s tests`：**36 tests OK**（0.1.0a3）；记录 `gate0/evidence/w4-unittest.txt`。
- `python examples/run_demo.py` 退出 0，`DEMO OK`（四条退出码仍为 0/1/2/3）；`run_mcp_smoke.py` 中
  MCP `serverInfo.version=0.1.0a3`，AC-02 返回 `isError=false, verdict=FAIL, violations=12`。
  记录：`w4-demo-transcript.txt`、`w4-mcp-smoke.txt`。
- JSON/Markdown 证据：`gate0/evidence/w4-ac01-pass.{json,md}`、`w4-ac02-merge2-fail.{json,md}`、
  `w4-extra-wire-fail.{json,md}`、`w4-missing-wires-unverified.json`。
- 机器可读清单：`gate0/evidence/w4-manifest.json`（由 `gate0/w4_probes/make_w4_manifest.py` 生成，
  记录 11 个证据文件与 11 个探针/快照文件的字节数与 SHA-256）。
- 旧 W1/W2/W3 的原始实验、报告与 `w3-*` 演示文本保持不改；它们对应其当时版本。

## 边界

这只补齐「已修改的导线是否落在允许范围」这一层可见性。它仍然只对单页 JLCEDA 网表 +
导线组做对账，不是 PCB 几何/DRC，不验证线宽、间距、载流、器件规格或电路功能，也不自动改板。
导线连接语义仍以官方返回的 WIRE 组/net 为准，工具不会从相交几何自行推导连通性。
