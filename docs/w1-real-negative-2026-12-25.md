# W1 真实负例：把 DIV_MID 误并入 VIN 后，gbyz 判 FAIL

更新：2026-12-25（W1）。本页只记录实际执行并重开复核的结果，不把合成测试当真实端到端证据。

**结论：AC-02 的真实 EDA 负例已补齐。** 在 Gate 0 的 `trial-divider-v2-candidate` 副本上，故意增加一条从 TP1（DIV_MID）到 VIN 导线端点的导线，使 `DIV_MID` 并入 `VIN`；`gbyz verify` 返回 **FAIL（退出码 1）**，同时 `targets` 与 `constraints` 均为 PASS（即目标改值与分压复算没问题，仍被保护项检查拦住）。关闭并重新打开工程后，规范化快照与改后一致。机器可读汇总见
[`w1-real-negative-summary.json`](../gate0/evidence/w1-real-negative-summary.json)。

## 1. 起点与改法

- 起点：把已通过 Gate 0 的 `gate0/trial-divider-v2-candidate` 整体复制为 `gate0/w1-negative-merge2`；没有动主工程。此时 R1=20k、R2=10k、TP1=V_HALF，网表为 `VIN={R1.1}`、`DIV_MID={R1.2,R2.1,TP1.1}`、`GND={R2.2}`。
- 实测基线：`gate0/w1_probes/w1-merge2-before.snapshot.json`。与 `w1-before.snapshot.json` 的 `components` 一致，仅 `source.parentProjectUuid/tabId` 因复制工程而变化；规范化时复制源的会话元数据不参与判定。
- 故意误改：调用编辑器级 `eda.sch_PrimitiveWire.create([560,270,620,270,620,500,280,500,280,440])`（见 [`try-primitive-merge.js`](../gate0/w1_probes/try-primitive-merge.js)），把 TP1 引脚 `(560,270)` 向外侧布到 VIN 导线的端点 `(280,440)`，没有显式指定 `net`。调用返回 `primitiveId=265fdc6d1f17b3dd`，`net` 在返回时为空；等待两秒后重读网表得到合并结果。
- 改后网表：`VIN={R1.1,R1.2,R2.1,TP1.1}`、`GND={R2.2}`，**`DIV_MID` 网络消失**。因此是真实的两网合并：`DIV_MID -> VIN`，不是只改字段或合成 fixture。

## 2. 验收器判定与退出码

在仓库根目录运行：

```powershell
gbyz verify --before gate0/w1_probes/v1-before.snapshot.json `
  --after gate0/w1_probes/w1-merge2-reopen.snapshot.json `
  --contract examples/contracts/gate0-ac01.json --format text
```

原始输出：[`w1-ac02-merge-verify.txt`](../gate0/evidence/w1-ac02-merge-verify.txt)；JSON：[`w1-ac02-merge-verify.json`](../gate0/evidence/w1-ac02-merge-verify.json)。实际结果：

- 退出码 **1**，`verdict="FAIL"`。
- `targets`: 1 项 PASS（R1.value 10k → 20k）。
- `constraints`: 1 项 PASS（`vout_nominal`：`12 * 10000 / (20000 + 10000) = 4 V`，范围 [3.6,4.4] V）。
- `unexpected_change`: 3 项 —
  `components.R1.pins.2.net: "DIV_MID" -> "VIN"`；
  `components.R2.pins.1.net: "DIV_MID" -> "VIN"`；
  `components.TP1.pins.1.net: "DIV_MID" -> "VIN"`。
- `net_membership_changed`: 2 项 — `DIV_MID` 移除 `R1.2,R2.1,TP1.1`；`VIN` 新增 `R1.2,R2.1,TP1.1`。
- `missing_evidence`: 0；`violations`: 5。目标与约束都通过，仍因受保护的网络成员/连接变化判 FAIL，不能假通过。

## 3. 落盘、重开与一致性

- 写入后用官方等待屏障落盘，并关闭会话；用新会话重新打开同一个工程、重新打开 P1 页、独立重读网表。
- 重开后的规范化快照 `gate0/w1_probes/w1-merge2-reopen.snapshot.json` 与改后立即读到的 `w1-primitive-merge-after.snapshot.json` **字节一致**（SHA-256 均为 `d8eb93be6c628ca7ba3e9d144d6e778853f0d8807d71881e08e38fe1999cae5a`），不是仅同一个会话里的内存回显。
- 最终工程文件（关闭后读盘）：`P1.esch2` 115655 bytes，SHA-256 `751b95babbbb28f0333689aed80c75cdf497e814c3c1a6a1ef0e48a04fa14c41`；根清单 `gai-bi-you-zheng-gate0.eprj3` 1455 bytes，SHA-256 `d62f8af8ef84b57027c528bbba2f979e26a0757062275ad3f470e4fb5f074dda`。其余文件哈希在汇总 JSON。

## 4. 不计入 AC-02 的探索记录

W1 过程中还试过两条没有被当作“真实两网合并”验收证据的路径，保留它们是为了不掩盖副作用：

1. `gate0/w1-negative-short`：用 `sch_SourcePrimitiveWire.add` 从前一个坐标把 R2.1 绕回 R2.2。结果不是两网合并，而是 `R1.2` 从 `DIV_MID` 脱网；验收器仍正确判 FAIL，但场景不符合 AC-02 的“合并”，不能冒充 AC-02。随后尝试 `sch_SourcePrimitiveWire.remove` 删除该线，**未恢复**原始网络（关闭重开后 `R1.2` 仍空，源文件也被编辑器重写）。该副本已作废，不能当干净基线。
2. `gate0/w1-negative-merge`：用 `sch_SourcePrimitiveWire.add` 从 TP1 引到 VIN 端点，只产生孤立网 `$1N6`，没有并入既有 WIRE 组，现有网络成员不变。它说明“源级 add”不会按预期自动并组；同样是失败探索，不写成通过。

最终计入 AC-02 的是 `gate0/w1-negative-merge2`，其上文第 1–3 节的证据闭环。操作只发生在试验副本，未修改 Gate 0 主工程、未直接写打开中的 `.eprj3` 磁盘文件。

## 5. W1 续补与边界

- 本页只记录 AC-02。同日续补的 AC-03（回执成功但重读仍旧值）、AC-04（真实 CLI 超时）、AC-05（真实快照 + 收紧验收带的约束失败）、AC-06（真实快照重复运行一致）见 [W1 全量补全记录](w1-full-acceptance-2026-12-25.md)。
- 本页只证明“故意改错时验收器能 FAIL 并有证据”，不证明验收器能阻止错误写入，也不证明 EDA 官方 DRC/电路功能正确性。失败探索 `w1-negative-short` / `w1-negative-merge` 仍不计入任何验收项。
