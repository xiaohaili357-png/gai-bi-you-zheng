# Gate 0 环境检查记录 — 2026-12-24

状态：**第一轮只读环境取证完成；Gate 0 尚未通过。**

检查时间：2026-12-24 21:33（Asia/Shanghai）
工作区：`C:\Users\31858\Desktop\jialichuangdasai`

本轮只读探测 EDA/CLI/会话；未新建或打开工程、未写 EDA 数据、未执行改值、未实现产品代码。唯一的环境变更是发现 Git 缺失后用 winget 安装了 Git。

| 项目 | 实测结果 | 状态 |
|---|---|---|
| 操作系统 | Microsoft Windows 11 家庭中文版，10.0.26100；PowerShell 5.1.26100.4652 | 已确认 |
| 嘉立创 EDA 专业版 | `D:\嘉立创\lceda-pro\lceda-pro.exe`，进程存在；CLI 帮助自报 `JLCEDA Pro 4.1.128.eafc08c8`；安装目录 version 文件为 `v41.2.1-jlc-sa-win-x64.6` | 已确认 |
| 官方 CLI bridge | `doctor` 返回 `ok:true`，`connected:true`，`bridgeVersion:4.1.128.eafc08c8`，`versionMatch:true`，`resultChannel:true`（durationMs 53，本轮返回） | 已确认 |
| 当前 EDA 会话 | `session list` 返回 1 个 `alive`、`headless:false`、`origin:"user"` 的会话；`path:null`，标题 `嘉立创EDA(专业版) - V4.1.128`。本轮未关闭或改动它 | 已确认 |
| 官方 CLI 帮助 | `lceda-pro --help` 返回 0；有 `open`、`session/`、`invoke`、`doc/`、`format/` 等命令。`open --help` 显示 `--path` 需要既有工程；不带 path 仅打开空编辑器 | 已确认 |
| DSH 中安装的 EasyEDA Agent Skill | 包 `easyeda-agent-dsh` 1.27.0；Skill frontmatter `easyeda-agent` version `1.27.0`；路径见下 | 已确认 |
| Python | 系统 `C:\Users\31858\AppData\Local\Programs\Python\Python311\python.exe` 为 3.11.2；DSH 随附 Python 3.12.14 | 已确认 |
| pytest | 系统 Python 导入 `pytest` 报 `ModuleNotFoundError`；本轮未安装第三方包 | 已确认（缺口） |
| Node.js | 不在 PATH；DSH 随附 `D:\deepseek\resources\runtime\primary-runtime\dependencies\node\bin\node.exe`，版本 v24.22.3 | 已确认（本项目首版不依赖） |
| Git | 初始不在 PATH，注册表卸载项也未发现。已通过 `winget install --id Git.Git -e --source winget ... --silent` 安装 Git.Git 2.56.1.2，返回 0 | **已补齐** |
| Git 可执行文件 | `C:\Program Files\Git\cmd\git.exe`，`git version 2.56.1.windows.2`；机器 PATH 已包含 `C:\Program Files\Git\cmd` | 已确认 |
| Git 身份 / GitHub | 全局 `.gitconfig` 不存在；`gh` 不在 PATH。尚未配置 author 身份，未登录 GitHub，无远端 | **待用户确认/登录** |
| 磁盘 | C: 约 198.3 GB 可用；D: 约 823.7 GB 可用 | 已确认 |

## 关键命令与原始回显要点

CLI 可执行文件：

```powershell
& 'D:\嘉立创\lceda-pro\lceda-pro.exe' --help
& 'D:\嘉立创\lceda-pro\lceda-pro.exe' doctor
& 'D:\嘉立创\lceda-pro\lceda-pro.exe' session list
& 'D:\嘉立创\lceda-pro\lceda-pro.exe' open --help
```

`doctor` 返回（省略日志与耗时以外的外层结构）：

```json
{"ok":true,"value":{"endpoint":"JLCEDAProfcc09029","connected":true,"bridgeVersion":"4.1.128.eafc08c8","versionMatch":true,"resultChannel":true}}
```

`session list` 返回要点：

```json
{"ok":true,"value":[{"status":"alive","headless":false,"origin":"user","path":null,"title":"嘉立创EDA(专业版) - V4.1.128"}]}
```

Git 安装与回读：

```powershell
winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements --silent --disable-interactivity
& 'C:\Program Files\Git\cmd\git.exe' --version
```

## 路径

- 官方 CLI/文档目录：`D:\嘉立创\lceda-pro\docs\`
- 已安装 CLI-AI 指南：`D:\嘉立创\lceda-pro\docs\cli-for-ai.md`
- 加载的 Skill 原文：`C:\Users\31858\.dsh\profiles\desktop\node_modules\easyeda-agent-dsh\.agents\skills\easyeda-agent\SKILL.md`
- 本轮读取的官方文档提示：`--help` 为命令与选项权威来源；`invoke` 外层 `ok:true` 只表示代码执行，不等于操作成功；编辑器打开工程时不要直接写磁盘工程；PowerShell 用管道或 `Start-Process -RedirectStandardOutput` 捕获输出。

## 当前结论与未完成项

- **已确认**：Python、嘉立创 EDA 客户端、CLI bridge 与 skill 均可用；Git 已补齐。
- **本地仓库**：已在 `gai-bi-you-zheng` 执行 `git init -b main` 并 `git add --all`，6 个骨架文档/忽略规则已暂存。`user.name`、`user.email` 均未配置，**未创建首次 Commit**；没有公开远端，未推送。
- **尚未做**：安装 `pytest` 或建虚拟环境；用 CLI 新建试验工程；读取 Gate 0 所需的导出/API 实测；生成改前改后快照；跑 AC-01～AC-06。
- **待用户确认**：GitHub 登录、待公开仓库的 owner/名称，以及首次提交使用的 author 邮箱。未配置前只做本地骨架，不冒充平台回执或提交证据。
- 本轮没有新增、关闭任何 EDA 会话，没有写工程文件，也没有调用 `invoke`。

下一小步：按已读 `--help`，先用官方能力创建「赛事期间新建」的小分压原理图工程并保存，确认 `.eprj3` 路径，再读官方 API/格式后采集稳定快照。
