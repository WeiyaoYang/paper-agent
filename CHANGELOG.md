# Changelog

本文件记录对使用者有影响的变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Changed

- 工具调用被拒绝时，模型会收到具体原因（字段校验、材料错误、规则冲突等）和修正提示，而不是笼统的失败信息；本地文件路径不会出现在返回内容中。
- `read_paper_pages` 每页只发送一次正文（按内容块或整页文本），不再附带坐标、解析元信息和本地路径，单次读取的数据量约减少一半以上。
- 理解验证的每项判分新增必填的 `answer_quote`：必须是用户对该题实际回复中的原话，程序逐题核对；未作答的题只能判为证据不足。候选记录中会显示判分依据。
- `config/planning.toml` 默认 `max_output_tokens` 提高到 16384，`timeout_seconds` 提高到 180。
- 文档重新整理为用户指南、架构说明、开发指南和便携版说明；开发过程记录不再放在仓库中。
- 发给模型的规则与行为说明中删除了开发进度类表述。
- 依赖改为只在 `pyproject.toml` 中声明，删除 `requirements.txt`。

### Added

- 导入论文时自动识别真实标题（PDF 元数据或首页最大字号的文字），不再用 `2211.14730v2` 这类文件名作标题；导入时没识别出的，解析后再用首页标题块补上。用 `--title` 指定的标题不会被改动。论文记录新增 `title_source` 字段（`user` / `filename` / `pdf`）。
- 模型输出被截断或未完成时，会话会给出明确提示（输出被截断／响应未完成），并在调用日志中记录原因。
- MIT 许可证。
- ruff 代码检查与格式化配置、`.gitattributes`、`.editorconfig`，以及在 Windows 上运行检查和离线测试的 GitHub Actions 工作流。
- 检索增强（RAG）设计草案、检索结果与检索片段的 JSON Schema、合成样例和契约测试（尚未接入学习流程）。

## [0.1.0] - 2026-10-27

首个公开版本。

### Added

- 论文材料：PDF 导入与按哈希去重、Docling / pdfplumber 解析、逐页正文与内容块位置、按页读取与导出。
- 学习流程：在一个 `chat` 会话中完成规划、自主调度、阅读、探讨、问答、知识记录和理解验证；验证后自动复盘，未通过时生成下一版规划，由用户决定结束或继续。
- 十类正式学习成果的 JSON Schema、引文核对与业务校验；候选记录需用户确认后才保存。
- 会话暂停、恢复与崩溃后的恢复点；调用预算与模型调用日志。
- PySide6 桌面工作台与 Windows 便携版（PyInstaller）构建、离线自检。

[Unreleased]: https://github.com/WeiyaoYang/paper-agent/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/WeiyaoYang/paper-agent/releases/tag/v0.1.0
