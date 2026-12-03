# 开发指南

面向修改、测试和发布 Paper Agent 的开发者。设计背景见 [架构说明](architecture.md)。

## 1. 开发环境

需要 Windows、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Python 3.11 以上（安装脚本默认使用 3.12）。

```powershell
. .\scripts\env.ps1                      # 把缓存、临时目录和 PYTHONPATH 限定在项目内
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e '.[models,desktop,docling,dev]'
.\.venv\Scripts\python.exe -m paper_agent init
```

可选依赖组（定义在 `pyproject.toml`）：

| 组 | 用途 |
|---|---|
| `models` | OpenAI 客户端与 `.env` 读取 |
| `desktop` | PySide6 桌面界面 |
| `docling` | Docling PDF 解析（体积大，首次使用会下载模型） |
| `build` | PyInstaller 便携版构建 |
| `dev` | ruff 代码检查与格式化 |

程序从源码目录读取 `prompts/`、`behaviors/`、`schemas/`、`config/` 和 `data/`，因此必须以可编辑方式（`-e`）安装，或使用便携版；普通 `pip install .` 安装后无法运行。

只用终端时可以不装 `desktop`。不装 `docling` 时，用 `--backend pdfplumber` 做轻量解析。

`paper_agent` 包在导入时会把 HuggingFace、torch、uv、pip 的缓存和 `TEMP` 指向项目内的 `.cache/` 和 `tmp/`（见 `runtime.py`），让便携版和源码版都不写入项目目录之外。

## 2. 测试与代码规范

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests     # 离线测试
.\.venv\Scripts\ruff.exe check src tests scripts              # 代码检查
.\.venv\Scripts\ruff.exe format src tests scripts             # 格式化
```

- 测试使用合成材料（`tests/fixture_data.py`）和模拟模型，不需要 API Key、个人数据或网络，也不产生费用。桌面测试以 Qt `offscreen` 模式运行。
- ruff 配置在 `pyproject.toml`：行宽 120，规则集 E/W/F/I/UP/B/SIM。提交前应通过 `ruff check` 和 `ruff format --check`。
- 换行符由 `.gitattributes` 统一：一般文件用 LF；`.ps1`、`.vbs`、`.pyw` 用 CRLF。
- GitHub Actions（`.github/workflows/ci.yml`）会在 Windows 上运行代码检查、格式检查和离线测试。

约定：

- 只有依赖可选或依赖平台的导入才放在函数内部（例如 `openai`、`docling`、`msvcrt`），其余导入放在文件顶部。
- 模型提交的结构用 JSON Schema 校验；唯一性、归属、引文真实性、状态转换等业务规则写在代码里，并配有测试。
- 同一个字段同时出现在 Schema、工具定义、行为说明（`behaviors/*.md`）和代码中。改字段时这几处要一起改，必要时提供旧数据的兼容处理。
- `prompts/` 和 `behaviors/` 是发给模型的指令，只写模型需要遵守的规则，不写开发进度或实现状态。

## 3. 项目结构

| 路径 | 内容 |
|---|---|
| `src/paper_agent/` | 源码，模块职责见 [架构说明](architecture.md#源码目录) |
| `prompts/` | 总规则（agent-policy）、调度（dispatch）、复盘（learning-review）指令 |
| `behaviors/` | 各学习行为与辅助阶段的说明，见 [行为说明](../behaviors/README.md) |
| `schemas/` | JSON Schema 与合成样例，见 [数据结构](../schemas/README.md) |
| `config/` | `planning.toml`（学习流程所用模型参数）、`model.toml`（连通测试）、`.env.example` |
| `templates/` | 首次初始化用的空白画像与知识框架 |
| `assets/` | 公开素材（`default-agent.svg`）；私人图标与插画只保留在本机，已被 Git 忽略 |
| `scripts/` | 安装、启动、快捷方式、源码导出、便携版构建 |
| `tests/` | 离线测试 |
| `docs/` | 文档；`docs/design/` 为尚未实现的设计草案 |
| `data/` | 本机数据，只有 `data/README.md` 纳入版本管理 |

## 4. 模型配置

`config/planning.toml` 用于规划、调度、行为和复盘；`config/model.toml` 只用于 `model-test` 连通测试。允许的字段：

| 字段 | 约束 | 说明 |
|---|---|---|
| `model` | 非空字符串 | 选择你的账号可以使用的模型 |
| `reasoning_effort` | `low` / `medium` / `high` | |
| `max_output_tokens` | 1–16384 | 推理 token 也计入；只按实际生成的数量计费 |
| `timeout_seconds` | 0–300 | 长输出需要足够的时间，否则超时会比 token 上限先触发 |

API Key 只放在 `config/.env.local`（`OPENAI_API_KEY`），不写入 toml 文件。

## 5. 排查命令

日常使用 `chat`。以下单项命令用于开发和排查问题；都在项目目录执行，可在子命令前加 `--data 目录` 指定数据目录。单项命令不受 chat 的进程锁保护，**不要与正在运行的学习会话同时使用**。

**材料（不调用模型）**

```powershell
.\scripts\run.ps1 list
.\scripts\run.ps1 import 'paper.pdf' --title '论文标题' --source '来源链接'
.\scripts\run.ps1 show PAPER_ID
.\scripts\run.ps1 check PAPER_ID
.\scripts\run.ps1 parse PAPER_ID [--backend pdfplumber] [--formula]
.\scripts\run.ps1 read PAPER_ID --start 2 --end 3
.\scripts\run.ps1 export PAPER_ID [--output 目录]
.\scripts\run.ps1 profile
.\scripts\run.ps1 model-config
```

`--formula` 会启用 Docling 的公式模型，需要额外下载，尚未充分验证。

**模型调用（产生费用）**

```powershell
.\scripts\run.ps1 model-test
.\scripts\run.ps1 plan PAPER_ID --goal '希望理解的内容'
.\scripts\run.ps1 plan-resume PLANNING_ID --reply '澄清回答'
.\scripts\run.ps1 behavior start reading PAPER_ID --plan-id PLANNING_ID --request '本次阅读要求'
.\scripts\run.ps1 behavior reply BEHAVIOR_ID --text '回答或补充要求'
.\scripts\run.ps1 learning-review BEHAVIOR_ID
```

**本地操作（不调用模型）**

```powershell
.\scripts\run.ps1 behavior show BEHAVIOR_ID
.\scripts\run.ps1 behavior pause BEHAVIOR_ID
.\scripts\run.ps1 behavior finish BEHAVIOR_ID
.\scripts\run.ps1 behavior decide BEHAVIOR_ID --choice end
```

可用的行为有 reading、discussion、qa、knowledge-recording、verification。verification 必须指定 `--plan-id`，其他行为指定后其记录才会计入该次学习的结果。验证保存后，先运行 `learning-review`，再运行 `decide end/continue`。

**定位问题**：会话状态在 `data/runs/chats/<chat_id>/state.json`；每个规划和行为的完整工具历史、模型响应与候选记录在 `data/runs/planning/`、`data/runs/behaviors/`；调用记录在 `data/logs/model-usage.jsonl`。

## 6. 发布

### 源码

GitHub 仓库的根目录就是本项目。`.gitignore` 排除了 `data/`（`data/README.md` 除外）、密钥、虚拟环境、缓存、构建产物和私人图片。

`scripts/release.ps1` 按白名单导出一份干净的源码目录和 `dist/paper-agent-source.zip`，不复制 `data/`、密钥、缓存或私人图片，适合在 Git 之外分发。

发布前：

1. 运行代码检查与全部测试。
2. 更新 `CHANGELOG.md` 和 `pyproject.toml` 中的版本号。
3. 打标签（如 `v0.2.0`），在 GitHub Releases 上传便携版 ZIP 和 SHA-256 校验文件。

如果曾经提交过密钥，仅加入 `.gitignore` 无法从历史中清除，需要另行处理并作废该密钥。

### Windows 便携版

```powershell
uv pip install --python .venv\Scripts\python.exe -e '.[models,desktop,docling,build]'
.\scripts\build-portable.ps1            # 公开素材；加 -Personal 使用本机私人配图（不要公开分发）
.\.venv\Scripts\python.exe scripts\archive-portable.py dist\portable\AgentWorkbench AgentWorkbench-Windows-x64-Public.zip --public
```

- 输出为 PyInstaller onedir：依赖在 `_internal/`，`schemas`、`prompts`、`behaviors`、`templates`、`config`、`assets` 和 `LICENSE.txt` 放在 EXE 旁边；`docs/portable.md` 会被复制为包内的 `README.txt`。
- `archive-portable.py` 按白名单打包，不包含 `data/`、`.cache/`、`tmp/` 或 `.env.local`。
- 如果旧的便携目录里含用户数据或密钥，构建脚本会拒绝覆盖。
- 自检：`AgentWorkbench.exe --portable-check`（离线检查界面、材料、模拟学习与恢复）；加 `--check-docling` 会实际运行 Docling 解析，首次可能需要联网下载模型，但不调用付费 API。启动异常记录在 `tmp/startup-error.log`。

已知的打包问题与处理方法：

PyInstaller 输出后，`build-portable.ps1` 会运行 `scripts/sanitize-portable.py` 做后处理，以解决以下已知问题：

1. 构建机 PATH 中其他软件的 DLL（如 ICU）可能导致 QtCore 加载失败：构建脚本限制了 PATH，后处理会移除来自项目、Python 运行时和 Windows 目录之外的 DLL。
2. `latex2mathml` 的符号表、`rapidocr` 和 `docling_parse` 的资源不会被默认 hook 收集：后处理显式复制这些包的数据文件。
3. 新版 torchvision 的扩展名（`_C_stable` 等）与默认 hook 不一致，会导致缺少 `nms` 算子：后处理显式复制该包的 `.pyd` 与 `.dll`。

便携版未签名，目前只在构建机上验证过，尚未在其他 Windows 电脑上复测。
