# Paper Agent · 个人论文学习工作台

一个在本机运行的论文学习 Agent。你指定一篇论文和想弄懂的问题，它结合你的个人画像和知识框架制定学习规划，自主选择讲解、问答、探讨或知识记录，最后用你的真实回答验证理解；没通过就针对缺口重新规划。所有学习成果都带有可核对的原文出处，保存在本地。

提供 Windows 桌面界面和终端两种入口，共用同一套学习流程。

```text
指定论文与目标 → 准备材料 → 制定学习规划
                              ↓
                   自主选择行为 ↔ 交互与保存
                              ↓
                       提问并验证理解
                    ↙                  ↘
             有缺口：重新规划      通过：确认结束
```

## 特点

- **规划与调度由模型决定，边界由程序保证**：选择读哪几页、先讲解还是先提问由模型判断；材料版本、引文、必经的理解验证、调用次数上限和保存由程序检查。
- **用真实回答验证理解**：正常结束前必须回答与目标相关的问题。每道题的判分都要引用你回答中的原话，没回答的题不能判为正确。
- **成果可追溯**：记录中的引文必须能在论文对应页找到原文；学习笔记、问答、知识点之间通过编号关联。
- **先审阅再保存**：模型整理的记录先展示给你，确认后才写入正式成果。
- **不自动重放可能计费的请求**：调用失败或中断时保留现场并停止，由你决定下一步。

## 下载 Windows 便携版

[**下载 Windows x64 便携版 ZIP**](https://github.com/WeiyaoYang/paper-agent/releases/latest/download/AgentWorkbench-Windows-x64-Public.zip) · [全部版本](https://github.com/WeiyaoYang/paper-agent/releases)

1. 下载约 413 MiB 的 ZIP，**完整解压**到可写目录（不要放在 Program Files）。
2. 双击 `AgentWorkbench.exe`。无需安装 Python；不要只复制 EXE，旁边的 `_internal` 等目录必须一起保留。
3. 按首次启动提示填写自己的画像和知识框架，导入 PDF，输入学习要求。
4. 首次发送时填写自己的 OpenAI API Key。

便携版未进行代码签名，Windows 可能提示未知发布者，请只从本仓库的 Releases 下载。

## 从源码安装（Windows）

需要 [uv](https://docs.astral.sh/uv/getting-started/installation/)。在项目目录的 PowerShell 中运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

脚本会在项目内创建 `.venv`（Python 3.12），安装模型客户端、桌面界面和 Docling，并初始化 `data/`。之后双击项目中的 **启动工作台.vbs** 即可打开桌面界面；也可以运行 `scripts\create-shortcut.ps1` 创建桌面快捷方式。

首次使用前请编辑：

- `data/results/1profile/current.json`：个人背景与学习偏好。不确定的掌握程度保持“未知”。
- `data/results/2knowledgeframework/knowledge.txt`：自己的知识分类。

API Key 保存在 `config/.env.local`（已被 Git 忽略）；可在首次发送时填写，也可以从 `config/.env.example` 复制。ChatGPT 订阅不包含 API 额度。

## 使用

- **桌面**：左侧管理聊天与文件夹，右侧对话。导入或拖入 PDF，输入学习要求；Enter 换行，Ctrl+Enter 发送。候选记录点“确认保存”，验证通过后选择“结束学习”或“继续学习”。
- **终端**：

  ```powershell
  .\scripts\run.ps1 chat
  .\scripts\run.ps1 chat '论文.pdf' --goal '理解方法的输入输出和核心直觉'
  .\scripts\run.ps1 chat --resume CHAT_ID
  ```

  回答可写多行，单独一行 `.` 提交；输入 `保存` 确认候选记录。`:do reading 具体要求` 指定下一行为，`:end` 请求验证后结束，`:pause` 暂停，`:stop` 提前退出（不算通过）。

完整说明见 [使用指南](docs/user-guide.md)。

## 费用与隐私

- 模型调用发往 OpenAI 官方 API（固定官方地址，`store=false`），会发送本次所需的论文片段、画像和知识框架，并按你的账号计费。
- 每次学习默认最多 40 次模型调用（`--max-calls` 可调，1–200）；次数上限不是金额上限。
- 论文、画像、聊天、运行记录都只保存在本机 `data/` 中，不会提交到 Git，也不包含在发布包里。

## 当前限制

- 面向单用户、一次一篇指定论文的本地学习；同一数据目录同时只能运行一个学习会话。
- 解析（尤其是公式、图片、扫描件）和模型的讲解、评分都可能出错；引文核对只证明原文位置存在，不证明解释正确。
- 尚未实现：跨论文检索（RAG 仍在[设计阶段](docs/design/rag.md)）、画像和知识框架的自动更新、被中断会话的一键恢复。
- 目前只提供并验证了 Windows 版本。

## 项目结构

```text
paper-agent/
├─ src/paper_agent/        程序源码
├─ prompts/  behaviors/    发给模型的规则与行为说明
├─ schemas/                数据格式约定（JSON Schema）
├─ config/  templates/  assets/
├─ scripts/                安装、启动、打包、发布
├─ tests/                  离线测试
├─ docs/                   文档
└─ data/                   本机数据（不进 Git）
```

### 源码 `src/paper_agent/`

| 文件 | 作用 |
|---|---|
| `agent/session.py` | 学习会话的总控：状态机（规划 → 选择行为 → 执行 → 复盘 → 结束决定）、调度下一行为、全会话调用上限、用户命令 |
| `agent/planning.py` | 制定学习规划；所有带工具的模型调用共用的有界循环；工具被拒时返回给模型的具体原因；读页结果的精简视图 |
| `agent/behavior.py` | 执行单个行为（阅读、问答、探讨、知识记录、理解验证）：工具交互、候选记录、确认保存、验证题号、结束决定 |
| `agent/review.py` | 验证后复盘：生成学习结果、汇总实际产生的记录，未通过时生成下一版规划 |
| `app/desktop.py`、`app/desktop_store.py` | 桌面工作台界面，以及聊天标题、文件夹、显示历史的保存 |
| `app/chat.py` | 终端对话界面；保证同一数据目录只有一个学习会话的文件锁 |
| `app/cli.py` | 命令行入口：`chat`、`import`、`parse`、`export` 等子命令 |
| `ingestion/` | PDF 归档与去重、Docling / pdfplumber 解析、按页读取、材料检查、导出 |
| `models/client.py` | OpenAI API 调用、模型配置校验、错误归类、用量日志 |
| `memory/profile.py` | 读取并检查个人画像（只读） |
| `storage/` | 原子写入 JSON；保存行为记录前核对引文、判分依据和归属 |
| `bootstrap.py` | 首次运行时创建 `data/` 目录和空白画像、知识框架 |
| `paths.py`、`runtime.py` | 定位项目根目录（源码或便携版）；把缓存和临时文件限定在项目目录内 |

### 给模型的指令与数据约定

| 路径 | 作用 |
|---|---|
| `prompts/agent-policy.md` | 总规则，每次调用模型都会发送 |
| `prompts/dispatch.md`、`prompts/learning-review.md` | 选择下一行为、学习复盘时的指令 |
| `behaviors/*.md` | 每种行为一份说明：何时选用、可用工具、产出什么。见 [行为说明](behaviors/README.md) |
| `schemas/*.schema.json` | 每类记录、候选记录和会话状态的字段约定；`examples/` 是检索契约的合成样例。见 [数据结构](schemas/README.md) |

### 配置、模板与素材

| 路径 | 作用 |
|---|---|
| `config/planning.toml` | 学习流程使用的模型、推理强度、输出上限、超时 |
| `config/model.toml` | 仅用于 `model-test` 连通测试 |
| `config/.env.example` | API Key 填写模板；真实密钥放在 `config/.env.local`（不进 Git） |
| `templates/` | 首次初始化时复制的空白画像与知识框架 |
| `assets/` | 公开素材：默认插图 `default-agent.svg`、下拉箭头 `chevron-down.svg`；本机私人图片被 Git 忽略 |

### 脚本 `scripts/`

| 文件 | 作用 |
|---|---|
| `install.ps1` | 一键安装：创建 `.venv`、安装依赖、初始化 `data/` |
| `run.ps1` | 运行命令的入口，如 `.\scripts\run.ps1 chat` |
| `env.ps1` | 把缓存、临时目录和 `PYTHONPATH` 限定在项目内，被其他脚本调用 |
| `create-shortcut.ps1` | 在桌面创建工作台快捷方式 |
| `build-portable.ps1`、`portable.spec`、`portable_entry.py`、`sanitize-portable.py`、`archive-portable.py` | 构建 Windows 便携版：PyInstaller 配置、入口与离线自检、修复已知打包问题、按白名单打包 ZIP |
| `release.ps1` | 按白名单导出不含私人数据的源码包 |

### 根目录文件

| 文件 | 作用 |
|---|---|
| `启动工作台.vbs` | 双击启动桌面工作台（不弹出控制台窗口） |
| `启动工作台.pyw` | 实际启动界面；失败时把错误写入 `tmp/startup-error.log` |
| `pyproject.toml` | 项目信息、依赖分组、ruff 代码规范配置 |
| `uv.toml` | 让 uv 的缓存放在项目内 |
| `CHANGELOG.md`、`LICENSE` | 版本变化、MIT 许可证 |
| `.github/workflows/ci.yml` | 推送后在 Windows 上自动运行代码检查与离线测试 |
| `.gitignore`、`.gitattributes`、`.editorconfig` | 忽略规则、换行符统一、编辑器格式 |

### 本机生成、不进 Git

| 路径 | 内容 |
|---|---|
| `data/` | **你的全部学习数据**：`results/` 十类正式成果（画像、知识框架、规划、论文、各类记录），`papers/` PDF 原件，`runs/` 会话与过程记录，`logs/` 调用日志。见 [数据目录](data/README.md)。备份时复制整个目录 |
| `config/.env.local` | 你的 API Key |
| `.venv/`、`.runtime/` | Python 虚拟环境与 Python 本体 |
| `.cache/` | 下载缓存，包括 Docling 解析模型 |
| `build/`、`dist/`、`tmp/` | 打包中间产物、成品与临时文件 |

除 `data/` 和 `.env.local` 外，以上内容都可以删除后重新生成。

## 文档

| 文档 | 内容 |
|---|---|
| [使用指南](docs/user-guide.md) | 安装、首次配置、桌面与终端操作、学习流程、暂停与故障处理 |
| [架构说明](docs/architecture.md) | Agent 循环、模块分工、工具与上下文、数据模型、可靠性设计 |
| [开发指南](docs/development.md) | 开发环境、测试与代码规范、排查命令、发布与便携版构建 |
| [数据结构](schemas/README.md) · [数据目录](data/README.md) · [行为说明](behaviors/README.md) | Schema 约定、本地数据布局、可选学习行为 |
| [设计草案](docs/design/) | 尚未实现的检索（RAG）设计 |
| [更新日志](CHANGELOG.md) | 版本变化 |

## 许可证

[MIT](LICENSE)。第三方依赖遵循各自的许可证。
