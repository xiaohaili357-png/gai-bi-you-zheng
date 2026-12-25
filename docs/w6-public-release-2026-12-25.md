# W6 · 公开交付验收与最终干净克隆复验（2026-12-25）

## 结论

W6 只补齐公开交付材料，不改 `gbyz` 判定算法、CLI/SDK API、版本号 `0.1.0a3`、快照 schema 或任何 EDA 证据。

- 仓库新增标准 Apache License 2.0 文本 [`LICENSE`](../LICENSE)，SHA-256 `9B5E770397975BFF4C4DC5EE492BE372BE50B956FBA234E93FC1FE57520B0B09`；README 与 `pyproject.toml` 标出 Apache-2.0，`pip show` 的 License 字段为 `Apache-2.0`。
- 新增 [`demo/README.md`](../demo/README.md)：演示视频说明、章节、复现方式、边界，以及统一参赛话题 `#嘉立创EDA AI生态热身赛`。完整视频本体仍是 `v0.1.0a2` 的非实时输出回放，原样保留；README 已注明 W4 后旧 W1 超时快照会多一条 `$wires` 缺证，a3 下为 `missing_evidence=5`，整体仍为 UNVERIFIED。
- 从公开 GitHub 仓库的提交 `e40371c` 做新的**干净克隆**（不复制工作区文件、不借本地未提交改动），在其上按 README 重新 editable 安装，实际从克隆目录导入 `gbyz 0.1.0a3`，运行全部自动测试、只读演示与 MCP smoke，全部通过。
- README 已补 W6 状态与目录；验收表新增 W6 小节。

## 干净克隆实测记录

- 仓库：<https://github.com/xiaohaili357-png/gai-bi-you-zheng>
- 被验提交：`e40371cf5b9cd29b009b8d08d6589eb36e228cf9`（`main`，已用 proxy 下 `git ls-remote` 与本地 `HEAD` 双核对）
- 克隆目录：`C:\Users\31858\AppData\Local\Temp\gbyz-w6-cleanclone-e40371c`（全新目录，来自 GitHub）
- 克隆后的 `git status --short --branch`：`## main...origin/main`（干净）
- 完整日志（9467 B）：[`gate0/evidence/w6-cleanclone-check.txt`](../gate0/evidence/w6-cleanclone-check.txt)

| 检查 | 实测结果 |
|---|---|
| 克隆 HEAD | `e40371cf5b9cd29b009b8d08d6589eb36e228cf9` |
| 安装前 import | 指向原先的 editable 主工作区（预期旧环境）；随后安装克隆目录，不把它当证据 |
| 安装 | `python -m pip install -e . --no-build-isolation` → exit 0 |
| 安装后 import | `…\gbyz-w6-cleanclone-e40371c\src\gbyz\__init__.py`，`0.1.0a3` |
| 全部测试 | `python -m unittest discover -s tests` → `Ran 39 tests in 1.523s`，`OK`，exit 0 |
| 一键只读演示 | `python examples/run_demo.py` → exit 0，`DEMO OK: 3 个真实工程判定 + 1 个契约错误路径均符合预期。` |
| MCP smoke | `python examples/run_mcp_smoke.py` → exit 0；serverInfo `gbyz-verify 0.1.0a3`，协议 `2024-11-05`；AC-02 `FAIL / exit_code=1 / violations=12 / missing=0` |
| 克隆状态 | 测试后 `git status --short --branch` 仍为 `## main...origin/main` |

测试命令在克隆根目录执行；克隆后先显示旧 import 路径是 Python editable 环境的正常现象，不能据此说已装在克隆里。日志保留了两条 import 输出，安装后路径切换到克隆目录后才采信测试结果。验收结束后，本机开发环境已重新安装回主工作树（同版本 editable）。

## 可复现命令

```powershell
git -c http.proxy=http://127.0.0.1:12450 clone https://github.com/xiaohaili357-png/gai-bi-you-zheng.git gbyz-w6-cleanclone-e40371c
cd gbyz-w6-cleanclone-e40371c
python -m pip install -e . --no-build-isolation
python -c "import gbyz; print(gbyz.__file__)"
python -m unittest discover -s tests
python examples/run_demo.py
python examples/run_mcp_smoke.py
```

代理只为本机访问 GitHub 的传输设置，不写入仓库；无代理环境可直接用 HTTPS 克隆。

## 赛事要求对照（只陈述已有证据）

| 要求 | 当前证据 | 状态 |
|---|---|---|
| GitHub 公开仓库，真实可追溯提交 | 赛事期间创建；`main` 共 13 个提交（截至 W6 代码提交 `e40371c`）；提交由 2026-12-24 起点连续推进至此 | 已具备，后续继续保留 |
| 中文 README + 目标验收表 | `README.md`、`docs/acceptance.md`，含安装、运行命令、各案例预期与边界 | 已具备 |
| 至少 3 个可运行案例 | `examples/run_demo.py` 实跑 PASS/FAIL/UNVERIFIED/ERROR 四路径；仓库有 39 个 unittest 与真实 W1–W5 快照/证据 | 已具备 |
| 演示视频 | `demo/gbyz-w3-demo.mp4` 已在仓库；`demo/README.md` 有章节、复现与边界说明，并保留话题标签 | 视频已归档；平台若另要求公开发布，仍待负责人操作 |
| 统一话题 `#嘉立创EDA AI生态热身赛` | README 首部完整保留；`demo/README.md` 首部完整保留 | 仓库内两处已核对；视频站点若另上传需在发布简介保留 |
| 公开源码与许可 | 新增 Apache-2.0 LICENSE；包元数据 License=Apache-2.0 | 已具备 |
| 使用模型/多厂商 | 未接模型，也未宣称；工具生态赛道不强制 | 不适用，不宣称已做 |

**尚未由本阶段完成、也未宣称完成的事项**：报名审核结果以活动页为准；比赛网站上的最终作品提交/视频发布由负责人按官方入口操作；没有模型或厂商实测；没有 PCB/DRC、仿真、打样、器件规格签核。本阶段把可公开复现的交付材料收口，不把“公开材料齐全”写成“赛事所有要求已完成”。

## 证据与版本

- 许可提交：`e40371c`（`docs: add Apache-2.0 license and package license metadata`）
- 干净克隆日志：`gate0/evidence/w6-cleanclone-check.txt`
- W6 文件字节与 SHA-256 清单：[`gate0/evidence/w6-manifest.json`](../gate0/evidence/w6-manifest.json)
- W6 结论与新增文件：本文件、`LICENSE`、`demo/README.md`、README 当前状态与目录、`docs/acceptance.md` 的 W6 小节
- 前序阶段保留：W1–W5 原始快照、评价、提交与 01–06 阶段报告原样不改；当前判定版本仍 `0.1.0a3`
