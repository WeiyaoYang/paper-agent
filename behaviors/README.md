# 行为说明

本目录中的 Markdown 是发给模型的行为说明：每个文件写明一种行为的用途、输入、可用工具和产物。执行、校验与保存由 `src/paper_agent/agent/` 中的代码完成；一个行为不必对应一个 `.py` 文件。

## 文件

| 文件 | 类型 | 用途 |
|---|---|---|
| [reading.md](reading.md) | 可选行为 | 读取并解释指定材料，保存阅读记录 |
| [discussion.md](discussion.md) | 可选行为 | 讨论观点、依据和限制，保存探讨记录 |
| [qa.md](qa.md) | 可选行为 | 灵活解释与问答，保存真实对话和反馈 |
| [knowledge-recording.md](knowledge-recording.md) | 可选行为 | 提炼相互关联的知识点与知识笔记，初始为未验证 |
| [verification.md](verification.md) | 必经行为 | 依据规划提问，按真实回答逐题判断，保存验证记录 |
| [learning-planning.md](learning-planning.md) | 辅助阶段 | 形成或修订学习规划 |
| [material-preparation.md](material-preparation.md) | 辅助阶段 | 规划前确认论文与内容版本可用 |
| [framework-change.md](framework-change.md) | 未启用 | 预留：修改知识框架 |
| [profile-change.md](profile-change.md) | 未启用 | 预留：修改个人画像 |

## 如何被使用

- **规划**：模型收到 `agent-policy`、`material-preparation`、`learning-planning` 的全文，以及五个可选/必经行为的简介。
- **调度**：每一步，调度模型收到各行为文件中第一个 `## 输入` 标题之前的部分作为简介，从中选择下一个行为。
- **执行**：选定行为后，模型收到 `agent-policy` 与该行为文件的全文。
- 未启用的两项不会出现在可选列表中。

因此，每个行为文件的开头（`## 输入` 之前）要能独立说明这个行为“何时选用”。

## 编写约定

- 只写模型需要遵守的规则：用途、边界、工具用法、提交要求。不写开发进度、实现状态或历史。
- 工具名、字段名与 `schemas/` 和代码保持一致；修改时一起更新（见 [开发指南](../docs/development.md#2-测试与代码规范)）。
- 不要求模型做程序已保证的事（编号、时间、用户原话由程序写入），也不要描述程序没有提供的工具。

总规则见 [prompts/agent-policy.md](../prompts/agent-policy.md)，正式记录结构见 [schemas/README.md](../schemas/README.md)。
