# 演示视频：改必有证 · W7 最终演示（v0.1.0a3）

`#嘉立创EDA AI生态热身赛`

**最新录制视频（W7，录制时版本 `v0.1.0a3`）**：[`gbyz-v0.1.0a3-demo.mp4`](gbyz-v0.1.0a3-demo.mp4)（1280×720，15 fps，H.264/yuv420p，32.73 s，669,902 B）。
封面：[`gbyz-v0.1.0a3-demo-cover.png`](gbyz-v0.1.0a3-demo-cover.png)。

> 本视频是 `v0.1.0a3` 真实命令输出的逐行脚本回放，**不是实时录屏**。画面中的 stdout 来自仓库内保存的真实快照与契约；没有配音，没有手动改结果行。旧的 [`gbyz-w3-demo.mp4`](gbyz-w3-demo.mp4) 是 `v0.1.0a2` 时的原始回放（30.2 s），保留为历史证据。所录 a3 的 AC-02 有 12 条违例（旧 a2 为 5 条）。
>
> **W8 / 当前版本 `v0.1.0a4` 说明**：W8 只收紧契约校验（未知字段、缺 `constraints` 等现在 ERROR/3），没有重录视频；本视频仍标录制时版本 a3，不冒充 a4。视频中使用的合法样例契约在 a4 下结论不变，见 [`W8 契约护栏记录`](../docs/w8-contract-guard-2026-12-25.md)。

## 视频讲什么

- **目标用户与场景**：AI Agent 或脚本改完原理图后，工程师／自动化流水线要独立回答“这次改版是否符合事先约定”，而不是只看命令是否返回 `ok:true`。
- **四条路径**：真实改值 → PASS（0）；真实误接线 → FAIL（1，a3 下 12 条违例）；真实 CLI 超时 → UNVERIFIED（2，旧超时快照缺 a3 的 `wires`，`missing_evidence=5`）；契约文件缺失 → ERROR（3）。前三条是工具判定，第四条是输入／工具错误，不与设计判定混写。
- **条件变化与异常处理**：误接线时目标与约束即使都 PASS，保护项违例仍使整体 FAIL；AC-02 的 12 条违例在同一 transcript 内分 ①/② 两屏完整展示（不删改输出）；超时或缺证时不得 PASS；契约缺失独立报告 ERROR。
- **当前状态的证据**：W4 把官方 WIRE 组 `id/net/points` 纳入快照；W5 在真实一次性副本上补了错单位 `20 kF` → FAIL 与官方 remove R1 → UNVERIFIED，但视频仍只展示 `examples/run_demo.py` 的四条路径，未逐帧播放 W5。W5/W4 原始证据见仓库 `docs/` 与 `gate0/evidence/`。
- **已完成与限制**：只验单页 JLCEDA 网表 + 官方 WIRE 组的最小垂直切片；不做 PCB/DRC、仿真、打样、真实器件签核或多模型实测。视频是真实输出回放，没有新增 EDA 写入。

## 自己复现

在仓库根目录（Python 3.11+）：

```powershell
python -m pip install wheel
python -m pip install -e . --no-build-isolation
python -m unittest discover -s tests
python examples/run_demo.py
python examples/run_mcp_smoke.py
```

当前 a3 实际：**39 个 unittest 通过**；`run_demo.py` 输出 `DEMO OK: 3 个真实工程判定 + 1 个契约错误路径均符合预期`。当前 W4 真实快照命令见根 README 的快速开始。

## 生成方式（可选）

```powershell
python demo/capture_w7_transcripts.py
python demo/build_demo_video_a3.py --ffmpeg <ffmpeg.exe>
```

`capture_w7_transcripts.py` 真实运行 `run_demo.py` / `run_mcp_smoke.py` 并把原始输出写入 `gate0/evidence/w7-demo-transcript.txt` 与 `w7-mcp-smoke.txt`；`build_demo_video_a3.py` 读取这两份真实 transcript 做逐行回放渲染（需要 Pillow 与 ffmpeg）。脚本不调用 EDA，也不运行实时测试；不要把它误称为“实时录屏”。详细记录：[`docs/w7-final-demo-2026-12-25.md`](../docs/w7-final-demo-2026-12-25.md)。

## 历史版本

- `gbyz-w3-demo.mp4`：W3 的 `v0.1.0a2` 原始回放（30.2 s）；当时的 AC-02 是 5 条违例，AC-04 是 4 条缺证，测试数 30，均已保留原样。
