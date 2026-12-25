# W7 最终演示刷新（2026-12-25，v0.1.0a3）

W7 不改判定、不改快照 schema、不改版本号（仍 `0.1.0a3`），只把仓库的演示材料对齐到
W4/W5 之后的当前版本。W3 的 `gbyz-w3-demo.mp4` 是 `v0.1.0a2` 的原始回放，原样留在
`demo/` 中作为历史证据；对外演示优先用 W7 的 `gbyz-v0.1.0a3-demo.mp4`。

## 为什么刷新

- W3 视频里 AC-02 还是 a2 的 **5 条违例**；完整 W4 加导线证据后，同一真实误接线在 a3 有 **12 条违例**
  （10 条 unexpected 含 7 条 wire 叶路径 + 2 条 net_membership_changed）。旧视频仍叫 a2，不应当作当前版本演示。
- W5 后自动测试是 **39 个**（W3 视频里写 30）。
- 当前 `run_demo.py` 的四条路径使用 W4 含导线快照；旧 AC-04 超时快照没有 `wires`，a3 下 `missing_evidence`
  由 4 增为 5，仍是 UNVERIFIED（不能因旧数据缺新字段而宣称 PASS）。

## 新增/修改的公开材料

| 文件 | 作用 |
|---|---|
| `demo/capture_w7_transcripts.py` | 真实子进程运行 `examples/run_demo.py` 与 `examples/run_mcp_smoke.py`，保存原始 UTF-8 输出为 `gate0/evidence/w7-demo-transcript.txt`（6,490 B）与 `w7-mcp-smoke.txt`（384 B）。只读，不触碰 EDA。 |
| `demo/build_demo_video_a3.py` | 由上述真实 transcript 逐行渲染 final replay，输出 `demo/gbyz-v0.1.0a3-demo.mp4` 与封面。针对 AC-02 的 12 条违例，把同一份 transcript 在安全行边界分成 ①/② 两屏；不删改行、改写结果或伪造结果。 |
| `demo/gbyz-v0.1.0a3-demo.mp4` | 1280×720、15 fps、H.264/yuv420p、32.73 s、669,902 B 的 a3 回放；仍明确是**非实时录屏**。 |
| `demo/gbyz-v0.1.0a3-demo-cover.png` | W7 最终回放封面。 |
| `examples/run_demo.py` | 只改首行提示 `真实 W1 快照` → `真实取证快照`；四案例、比较逻辑与退出码都不变。 |

## 实测结果（2026-12-25）

- 运行 `demo/capture_w7_transcripts.py`：两个真实子进程均 exit 0；transcript 含 AC-01 PASS/0、
  AC-02 FAIL/1（12 violations）、AC-04 UNVERIFIED/2（missing=5）、缺失契约 ERROR/3，并以 `DEMO OK` 结束。
- `w7-mcp-smoke.txt`：stdio MCP 2024-11-05，`gbyz_verify` 对 AC-02 返回 FAIL，`isError=false`，`violations=12`。
- `python -m unittest discover -s tests`：`Ran 39 tests`、`OK`（日志 `gate0/evidence/w7-unittest.txt`）。
- 视频抽帧人工检查：标题、矩阵页、AC-02 两屏、末尾复现页均为 v0.1.0a3；AC-02 两屏包含从“判定 FAIL (exit 1)”
  到 `violations=12` 的完整真实输出，没有内容超出屏幕。

## 生成命令

```powershell
python demo/capture_w7_transcripts.py
python demo/build_demo_video_a3.py --ffmpeg <ffmpeg.exe>
```

`build_demo_video_a3.py` 需要 Pillow 与 ffmpeg；`capture_w7_transcripts.py` 使用标准库。
回放脚本不会调用 EDA，也不新增写入；它不是实时录屏，不冒充实时执行。

## 边界

- 仍然只是单页原理图 JLCEDA 网表 + 官方 WIRE 组的最小垂直切片；不含 PCB/DRC、SPICE、BOM 制造、
  真实器件签核或电气功能证明。
- 不含多模型/多厂商实测，也没有模型 provider 接入；不是自动改板工具。
- 上传演示视频或填写站外简介须由负责人操作；根 README 与 `demo/README.md` 已保留统一话题
  `#嘉立创EDA AI生态热身赛`。W7 未把视频上传到任何站外入口。
