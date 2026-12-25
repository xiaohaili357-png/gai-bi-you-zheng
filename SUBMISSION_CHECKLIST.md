# 提交前验收清单（W11，2026-12-25）

> 本清单只记录仓库侧可核验的事实。赛事页面的最终提交、视频在站外的发布、报名审核与任何账户/付款操作仍由项目负责人本人确认；这份清单不声称主办方已通过评审。

## 本轮结论

公开仓库的代码验收对象是 **`6d7dd3e4c071a96bbdd057daeabd4a4d2f03cb59`**（v0.1.0a5）。把它从 GitHub 克隆到空临时目录，先核实克隆内 HEAD 与远端 `main` 一致，再在该克隆内做 editable 安装和全量验证：**49 个 unittest OK（3.301 s）、验收矩阵 14/14、`run_demo.py` 退出 0、MCP smoke 退出 0、`gbyz --version = 0.1.0a5`，验证后克隆的 git 工作区仍干净**。W11 的清单/记录提交只追加文档与证据，不改判定代码；此前 W10 的 6d7dd3e 仍是本轮代码测试对象。

## 官方提交要求对照

| 官方要求 | 仓库侧核对结果 | 复核入口 |
|---|---|---|
| 公开 GitHub 仓库，源码与开发记录可访问 | 公开仓库匿名 ls-remote 的 `main` 与克隆 HEAD 均为 6d7dd3e；没有用本地工作区充当克隆。 | <https://github.com/xiaohaili357-png/gai-bi-you-zheng>；[`w11-cleanclone.txt`](gate0/evidence/w11-cleanclone.txt) |
| 中文 README、安装、运行命令、预期、限制 | README 与验收表均为中文；本轮重查内部链接 0 处失效（脚本另见 link audit 证据）。 | [`README.md`](README.md)、[`docs/acceptance.md`](docs/acceptance.md)、[`w11-link-audit.txt`](gate0/evidence/w11-link-audit.txt) |
| 从项目启动起保留真实、连续 Commit/PR | 从 2026-12-24 21:38 初始提交到 W10 6d7dd3e 共 19 个提交，其后 W11 追加一份文档/证据提交；无补写或伪造历史。 | `git log --oneline --reverse`；W11 记录 |
| 至少 3 个可运行测试案例 | 一条 `python examples/run_acceptance_matrix.py` 复跑 14 条真实 CLI 用例：PASS 3、FAIL 3、UNVERIFIED 2、ERROR 6，`MATRIX OK: 14/14 passed; 0 mismatch`；`run_demo.py` 的四路真实输出回放也通过。 | [`examples/run_acceptance_matrix.py`](examples/run_acceptance_matrix.py)、[`w11-cleanclone.txt`](gate0/evidence/w11-cleanclone.txt) |
| 中文 README、目标验收表、测试和证据一致 | 当前 0.1.0a5；49 个 unittest、14/14 矩阵、4 个 demo 路由、MCP smoke 均通过；w10 manifest 保留 19 个文件的哈希。 | [`w10-manifest.json`](gate0/evidence/w10-manifest.json)、[`w11-cleanclone.json`](gate0/evidence/w11-cleanclone.json) |
| 项目演示视频，说明场景/操作/结果/限制 | [`demo/gbyz-v0.1.0a3-demo.mp4`](demo/gbyz-v0.1.0a3-demo.mp4)：1280×720、15 fps、H.264/yuv420p、32.73 s、669,902 B；由真实子进程输出逐行回放（**非实时录屏**）。录制版本是 a3；之后 W8–W10 未重录，README 已如实标注，没有把旧视频说成 a5。 | [`demo/README.md`](demo/README.md)、[`docs/w7-final-demo-2026-12-25.md`](docs/w7-final-demo-2026-12-25.md) |
| 统一参赛话题保留在 README 与视频说明/简介 | README.md 与 demo/README.md 各包含 **`#嘉立创EDA AI生态热身赛`**；官方提交时请把同一话题保留在站外视频简介/标题中（该站外发布动作不在本轮仓库操作内）。 | [`README.md`](README.md)、[`demo/README.md`](demo/README.md) |
| 开源许可 | Apache-2.0 [`LICENSE`](LICENSE)，`pyproject.toml` 的 license 元数据为 Apache-2.0。 | [`LICENSE`](LICENSE)、[`pyproject.toml`](pyproject.toml) |
| 干净克隆可按 README 复现 | 在 `%TEMP%\gbyz-w11-cleanclone-6d7dd3e` 的干净克隆中，`pip install -e . --no-build-isolation` 后 import 指向克隆内 0.1.0a5；验证后 `git status` 仍只有 `## main...origin/main`。验证后已把本机全局 editable 安装恢复为主工作区 0.1.0a5。 | [`gate0/w11_probes/capture_w11_cleanclone.py`](gate0/w11_probes/capture_w11_cleanclone.py)、[`w11-cleanclone.json`](gate0/evidence/w11-cleanclone.json)、[`w11-local-restore.txt`](gate0/evidence/w11-local-restore.txt) |

## 干净克隆的实测读数

| 步骤 | 读数 |
|---|---|
| 克隆来源 | 公开 GitHub `main`（经本机代理）；`git_head = 6d7dd3e4c071a96bbdd057daeabd4a4d2f03cb59`；`git status --short --branch` = `## main...origin/main` |
| 安装前导入 | 全局环境还指向旧的 W6 临时克隆 0.1.0a3 — **不作为证据**，只说明为何必须重新安装再测。 |
| 安装 | Python 3.11.2 / pip 22.3.1，克隆目录内 `python -m pip install -e . --no-build-isolation` 退出 0 |
| 安装后导入 | `C:\Users\31858\AppData\Local\Temp\gbyz-w11-cleanclone-6d7dd3e\src\gbyz\__init__.py`，版本 `0.1.0a5` |
| 全量测试 | `Ran 49 tests in 3.301s`，`OK` |
| 验收矩阵 | `MATRIX OK: 14/14 passed; 0 mismatch` |
| 演示 / MCP | `run_demo.py` 退出 0（`[DEMO OK]`）；`run_mcp_smoke.py` 退出 0（`[MCP OK]`，`isError=false`） |
| 输出入口 | `gbyz --version` → `0.1.0a5`；验证后 `git status --short --branch` 仍为 `## main...origin/main` |

完整 stdout/stderr 与退出码见 [`gate0/evidence/w11-cleanclone.txt`](gate0/evidence/w11-cleanclone.txt)；机器可读摘要见 [`gate0/evidence/w11-cleanclone.json`](gate0/evidence/w11-cleanclone.json)。本地环境恢复见 [`w11-local-restore.txt`](gate0/evidence/w11-local-restore.txt)。

## 必须由负责人确认 / 仍未做的外部动作

- 本次 W11 **没有**操作赛事官网的最终提交、视频上传/站外发布、报名审核或任何账号付款动作；活动页报名审核状态请以本人看到的页面为准。
- 官方要求视频发布说明保留统一话题；仓库的 `demo/README.md` 已备好，但站外发布与话题仍需本人在提交时执行。
- 仍未接入模型 provider、未验证多厂商兼容；工具生态赛道允许按需接入模型。也没有 PCB/DRC、SPICE、真实器件规格或打样实测结论；这些是已声明的能力边界，不应当作完成项。
