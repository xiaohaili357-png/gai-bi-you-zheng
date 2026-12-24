# Gate 0 技术取证结果 — 2026-12-24

状态：**官方 CLI 新建 → 读取 → 改值 → 等屏障 → 重开 → 复核的手工链路已跑通；内部 Gate 0 已签核（原格式告警已由候选 v2 解除）。v0.1 alpha 垂直切片已在此真实快照上通过 AC-01，AC-02～AC-06 为合成测试。**

本轮用官方 `easyeda-eprj3-skill` 参考生成器在赛事期间新建了独立小工程，然后用官方 CLI 的公开 API 走查改值链路。它是后续验收的实测基线，不是 `改必有证` 工具的验收结果。原始证据在 [`gate0/`](../gate0/)，归一化汇总见 [`gate0/evidence/gate0-comparison.json`](../gate0/evidence/gate0-comparison.json)。

## 1. 本轮确认了什么

| 问题 | 实测结果 | 证据 |
|---|---|---|
| 能否从零生成一个可打开的 `.eprj3`？ | 能。新建 3 元件、3 网络、8 段导线的分压/测试点工程：R1=10k、R2=10k、TP1=V_HALF；`Schematic1/P1`。 | `gate0/trial-divider-v1/`、`gate0/build-v1.log` |
| 改值要用哪个字段？ | 用 `SCH_SourcePrimitiveComponent.update` 更新业务属性 `Name`。改后原理图与网表 `Name` 为 20k；`DeviceName` 仍是器件名 10k，不能把两者混为同一个字段。 | `gate0/probes/r1-name-update-response.json`、`source-components-v1-*.json`、`netlist-v1-*.json` |
| 异步写入后是否真的持久化？ | `invoke` 外层 `ok:true` 之后等到了 `waitForPersistReady`（waitedMs 358，pendingDocs 空）与 `waitForAllDocsConsistent`（true）；关闭会话后从磁盘重开，源对象、网表和截图仍显示 R1=20k、R2=10k，拓扑与测试点不变。 | `gate0/probes/reopen-source-v1-after.json`、`reopen-netlist-v1-after.json`、`gate0/evidence/ui-after-reopen-zoom.png` |
| 如何证明“只改了该改的”？ | 改前/改后源对象逐叶比较只有 `R1.value.properties.Name`：`10k → 20k`；官方 JLCEDA 网表逐叶比较只有 `.components.gge1.props.Name`：`10k → 20k`；重开后与改后相同。 | `gate0/evidence/gate0-comparison.json` |
| 是否所有校验都绿？ | v1 原始输出被官方 `format validate` 报 1 error、1 warning、1 info；已定位为参考生成器 A4 模板的悬空 OBJ 引用与缺 `CANVAS`，用只改格式的候选 v2 解除：`--fail-on-problem` 退出 0，0 error、0 warning，余 1 条跨文档 info。v1 仍保留为失败基线。 | `gate0/cli-format-validate-v1-P1.txt`、`gate0/cli-format-validate-v2-final-P1.json`、[格式修补记录](gate0-format-remediation-2026-12-24.md) |

## 2. 复现步骤与命令

1. 在本地参考目录使用官方 `easyeda-eprj3-skill` 2.2.13 的 `scripts/build.js`，以 `gate0/draft-design-v1.json` 生成工程：

   ```powershell
   node <ref>/scripts/build.js --design gate0/draft-design-v1.json `
     --dir gate0/trial-divider-v1 --schematic-only `
     --report gate0/build-report-v1.json
   ```

   v0 曾只填 `value` 而原理图仍显示 `RES`；查生成说明后 v1 给 R1/R2 加上 `name` 才得到 10k/10k。v0 保留作失败样例，不覆盖。

2. 用 `lceda-pro open --path gate0/trial-divider-v1/gai-bi-you-zheng-gate0.eprj3` 打开，记录 `open` 返回的 sessionId；调用 `SCH_SourcePrimitiveComponent.get` 和 `SCH_Netlist.getNetlist("JLCEDA")` 取改前快照。改前快照为 `gate0/snapshots/v1-before/`。
3. 用 `SCH_SourcePrimitiveComponent.update` 提交完整业务属性表（保留部分：`Designator`、`Name`、`Description`、`3D Model*`、`Relevance`、`Reuse Block`、`Group ID`、`Channel ID`；剔除 `Symbol`、`Device`、`Footprint`、`Unique ID` 等保留键），把 R1 的 `Name` 改为 `20k`。随后按文档顺序等待 `SCH_SourceDocument.waitForPersistReady` 和等待文档/派生视图一致的 `SCH_Document.waitForAllDocsConsistent`。
4. 再用同一 API 读改后源对象和网表；关闭并销毁会话后重新 `open`，再次读取并截图。改后快照为 `gate0/snapshots/v1-after/`，重开取证在 `gate0/probes/reopen-*`。
5. 用已安装客户端的 `lceda-pro format validate --file .../P1.esch2` 独立核验；结果不通过（见下），本轮没有把它抹掉或把自生成报告当成全绿。

## 3. 事实、数字与可复算结果

- 工程目录：`gate0/trial-divider-v1/`；项目 ID `055e4042127e2a8a7c430441386c94de8805c2b2e72b5bc92683c1d83ebbe572`；页面 `Schematic1/P1`，页面 UUID `fc92117542867b7a`。
- 改前：R1 `Name=10k`、R2 `Name=10k`、TP1 `Name=V_HALF`；R1.1=VIN、R1.2=DIV_MID、R2.1=DIV_MID、R2.2=GND、TP1.1=DIV_MID。
- 改后：只有 R1 `Name=20k`；R2、TP1、所有引脚—网络映射不变。R1 的 `DeviceName` 仍为 `10k`（库器件名，未改）。
- 归一化文件摘要（SHA-256）：
  - 改前 manifest `441e9d77…a47623f9`，P1.esch2 `f358fa00…441e93ecc`；
  - 改后 manifest `d2852ec7…caaf16e0c`，P1.esch2 `12ff9a38…9b0f1457f`；
  - 改后与重开后磁盘四个文件均未再变化。恒定的 `Schematic1.ecfg` = `c5b4c6d1…d61c26d1241`；`Schematic1.evar` = 空文件 SHA-256 `e3b0c442…b855`。
- 未用示波器、打样或电路仿真证明电路性能。若按契约输入 `vin=12 V`：改前 `12×10/(10+10)=6 V`，改后 `12×10/(20+10)=4 V`。这只是契约/计算示例，不是实测；正式验证须由 v0.1 契约复算并判定。

## 4. 未解决项与边界

1. **官方格式校验器告警（已用候选 v2 解除）**：`format validate` 对 v1 的 `P1.esch2` 返回 `value.ok:false`：`REF_DANGLING`（OBJ.content 引用缺失图片 BLOB `56eab000776c877d1322f55b5cf782d47e0f458623dfd2bbcc2fb4c34ddd8233`，SYMBOL docUuid `40fd548a2991f090`）、`COMPANION_MISSING`（SCH_PAGE `fc92117542867b7a` 缺少 CANVAS）、`REF_UNVERIFIABLE`（META.schematic 指同工程其他文档）。已定位为参考生成器 A4 模板缺陷；候选 v2 仅删除悬空 OBJ 对两行并插入一条 CANVAS，严格校验通过（退出 0，0 error/0 warning，仅剩跨文档 info）。上游生成器缺陷未修，v1 保留作失败基线。详见 [格式修补记录](gate0-format-remediation-2026-12-24.md)。
2. `build-report-v1.json` 的 `validate.errors/warnings` 为空、`erc.errors/warnings` 为空、`audit.ok:true`、`lint.score:100` 是该参考生成器和内置检查的结果，不等于上面独立官方校验器的结果。
3. 本文初稿时 v0.1 尚未实现；2026-12-24 晚已补上 CLI/SDK 与自动测试，实际验收状态见 [`acceptance.md`](acceptance.md) 与 [README](../README.md)。本轮手工 Gate 0 取证本身仍是后续自动验收的原始证据。
4. 改值写入会话 `028c16f3-…` 已在改后快照保存后关闭销毁；最终重开会话 `fa1d86d3-…`（renderId 5）在写本文时仍为 `alive`，保留只读窗口供人工查看。没有修改任何旧工程或旧记录来充数。

## 5. 下一步

已完成：`snapshot normalizer → diff → 保留约束/AST 约束复核 → JSON 报告与退出码` 的 v0.1 alpha。真实 AC-01 由 `gbyz verify` 对 `netlist-v1-before/after` 得到 PASS（退出码 0，`vout_nominal=4 V`），重开后的快照同样 PASS；对修补候选 v2 重开后的 `v2-final-netlist.json` 也 PASS；报告存在 `gate0/evidence/gbyz-ac01-*`。AC-02～AC-06 目前为合成测试，真实端到端仍待补。内部 Gate 0 已签核，但上游生成器模板缺陷未修；正式产品若重新打开工程执行写操作，复用 `waitForPersistReady → waitForAllDocsConsistent → 重开读回` 的取证顺序，不靠 `ok:true`。
