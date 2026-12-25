# 演示视频：改必有证 · W3 可提交版

`#嘉立创EDA AI生态热身赛`

视频文件：[`gbyz-w3-demo.mp4`](gbyz-w3-demo.mp4)（1280×720，15 fps，H.264/yuv420p，30.2 s，543,040 B）  
封面：[`gbyz-w3-demo-cover.png`](gbyz-w3-demo-cover.png)

> 本视频是 `v0.1.0a2` 真实命令输出的逐行脚本回放，**不是实时录屏**。画面中的 stdout 来自仓库内保存的真实 W1 快照；没有配音，没有手动改结果行。原始证据、后续 W4/W5 更强版本与最新说明见仓库根目录的 [README](../README.md)。

## 视频讲什么

- **目标用户与场景**：AI Agent 或脚本改完原理图后，工程师／自动化流水线要独立回答“这次改版是否符合事先约定”，而不是只看命令是否返回 `ok:true`。
- **演示的四条路径**：真实改值 → PASS（0）；真实误接线 → FAIL（1）；真实 CLI 超时 → UNVERIFIED（2）；契约文件缺失 → ERROR（3）。前三条是工具判定，第四条是输入／工具错误，不与设计判定混写。
- **真实输入与可核验结果**：画面给出命令、契约要点、差异、约束代入、违例计数与退出码。对应文件在 [`gate0/evidence/w3-demo-transcript.txt`](../gate0/evidence/w3-demo-transcript.txt) 与 [`examples/run_demo.py`](../examples/run_demo.py)。
- **条件变化与异常处理**：误接线时目标与约束即使都 PASS，保护项违例仍使整体 FAIL；超时或缺证时不得 PASS；契约缺失独立报告 ERROR。
- **已完成与限制**：只验单页 JLCEDA 网表 + WIRE 组的最小垂直切片；不做 PCB/DRC、仿真、打样、真实器件签核或多模型实测。视频是 W3 时的 `a2` 版本证据，a3 后续补充见 README；回放没有新增 EDA 写入。

## 自己复现

在仓库根目录（Python 3.11+）：

```powershell
python -m pip install wheel
python -m pip install -e . --no-build-isolation
python -m unittest discover -s tests
python examples/run_demo.py
python examples/run_mcp_smoke.py
```

当前 a3 版本预期：39 个 unittest 通过；`run_demo.py` 输出 `DEMO OK: 3 个真实工程判定 + 1 个契约错误路径均符合预期`。注意 W4 之后旧 W1 超时快照会多出一条 `$wires` 缺证（`missing_evidence=5`），整体仍为 UNVERIFIED；当前 W4 真实快照命令见根 README 的快速开始。

## 生成方式（可选）

```powershell
python demo/build_demo_video.py --ffmpeg <ffmpeg.exe>
```

需要 Pillow 与 ffmpeg。脚本读取保存的命令输出做逐行渲染，不调用 EDA，也不运行实时测试；不要把它误称为“实时录屏”。
