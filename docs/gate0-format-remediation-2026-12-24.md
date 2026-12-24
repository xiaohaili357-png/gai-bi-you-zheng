# Gate 0 格式告警定位与候选 v2 修补 — 2026-12-24

状态：**已用候选 v2 解除阻断，内部 Gate 0 通过。** v1 是参考生成器的原始输出，保留作失败基线；候选 v2 只修模板级的两处格式问题，未改电气内容。上游 `easyeda-eprj3-skill` 的 A4 模板缺陷仍在，本项目不声称已修复上游。

## 1. v1 的三个 validator 提示

`lceda-pro format validate --file gate0/trial-divider-v1/sch/Schematic1/P1.esch2` 返回：

- **ERROR `REF_DANGLING`**：SYMBOL `40fd548a2991f090` 的 OBJ（`recordIndex=34`、`id=e727`）引用 `blob:56eab000…dd8233`，但文件内没有该 BLOB。
- **WARNING `COMPANION_MISSING`**：SCH_PAGE `fc92117542867b7a` 没有必需的 `CANVAS` 行。
- **INFO `REF_UNVERIFIABLE`**：`META.schematic` 指向同工程另一个文档，单文件校验无法核实；这是跨文件引用提示，不是设计错误。

定位：`gate0_refs/easyeda-eprj3-skill-main/scripts/lib/frame-a4.js` 的 A4 标题栏模板带有默认图片 OBJ，生成器没有写出它引用的 BLOB；同模板也没有写入页面 `CANVAS`。v0/v1 都有这两项，与 R1 改值无关。

## 2. 最小修复与证据

- 脚本：`gate0/probes/make_v2_candidate.py`。从 v1 复制出 `gate0/trial-divider-v2-candidate/`，仅删除那条 OBJ 和对应 `ELE_PLACEHOLDER` 两行，并在 SCH_PAGE DOCHEAD 的 META 前写入一条 `CANVAS`。
- 精确差分：`gate0/evidence/v1-vs-v2-candidate.diff`，恰好删 2 行、加 1 行；没有改元件、属性、导线、网络或页面 UUID。
- 严格官方校验（候选关闭后、重开前）：`lceda-pro format validate --file <v2-candidate>/sch/Schematic1/P1.esch2 --fail-on-problem` → 退出码 **0**，外层 `ok:true`、`value.ok:true`，**error 0 / warning 0 / info 1**（仅 `REF_UNVERIFIABLE`）。完整返回在 `gate0/cli-format-validate-v2-final-P1.json`。
- 候选经官方 CLI 重开并等待 `openDocument` 就绪（`gate0/probes/v2-final-open-page.json`，页 UUID 不变）后，用 `SCH_SourcePrimitiveComponent.get` 与 `SCH_Netlist.getNetlist("JLCEDA")` 重读：R1 `Name=20k`、R2 `Name=10k`、TP1 `Name=V_HALF`；R1.1=VIN、R1.2=DIV_MID、R2.1=DIV_MID、R2.2=GND、TP1.1=DIV_MID。原始响应 `gate0/probes/v2-final-source.json`、`gate0/probes/v2-final-netlist.json`。
- 验收器对真实改前 v1 网表 → 重开后的 v2 候选网表复跑：`gbyz verify --before gate0/probes/netlist-v1-before.json --after gate0/probes/v2-final-netlist.json --contract examples/contracts/gate0-ac01.json` → **PASS / 退出 0**；目标 R1.value `10k → 20k`，约束 `vout_nominal=4 V ∈ [3.6,4.4] V`，`unexpected_changes=0`。见 `gate0/evidence/gbyz-ac01-v2-final.txt`、`gate0/evidence/gbyz-ac01-v2-final.json`。
- 重新打开后的候选截图：`gate0/evidence/ui-v2-candidate-reopen-full.png`、`gate0/evidence/ui-v2-candidate-reopen-zoom.png`；汇总与文件 SHA-256 在 `gate0/evidence/gate0-v2-final-summary.json`。

## 3. 事实边界

- 候选在复制并重开后被分配新的工程 `projectId`（`6cc25b76…e8c1607ab`）与 tabId；这些运行身份以及页面标题栏时间不进入验收器的规范化快照。验收器只对稳定业务字段（元件集合、value、deviceName、footprint、pin→net 等）对账。
- v1 的官方写入/等待/重开证据仍有效，未被覆盖；v2 候选是**同一工程目录的格式修补副本**，不是重新手写一个新项目。Candidate 目录名因 Windows 文件占用而未能改成 `trial-divider-v2`，路径以实际为准。
- 本轮没有改上游生成器，也没有改应用安装；后续重新生成工程时需应用同样模板修补，或将此列为我们已知的生成器限制。
- 尚未做真实 EDA 误接线、回执成功但旧值、真实读取超时；AC-02～AC-06 仍是合成/隔离测试。Gate 0 只在“从新建到可复算验收”这条手工链路内签核，不代表产品完整完成。
