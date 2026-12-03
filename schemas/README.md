# 数据结构约定

本目录是 JSON Schema（Draft 2020-12）。正式记录保存在 `data/results/`；Schema 只校验结构，归属、唯一性、引文真实性和状态转换等业务规则由程序检查。十类正式信息（见 [架构说明](../docs/architecture.md#7-数据模型)）与 Schema 文件并不一一对应：同一类信息可能有多个部分，候选记录和运行状态也有自己的结构。

## 文件一览

| 文件 | 用途 | 是否已接入 |
|---|---|---|
| `paper.schema.json` | 论文登记 | 写入时校验 |
| `paper-content.schema.json` | 一个解析版本的正文与位置 | 写入时校验 |
| `learning-note.schema.json` | 学习笔记的 planning 部分 | 规划工具与保存 |
| `learning-result.schema.json` | 学习笔记的 result 部分 | 复盘保存 |
| `reading-record.schema.json` | 阅读记录 | 候选与保存 |
| `qa-record.schema.json` | 普通问答记录 | 候选与保存 |
| `discussion-record.schema.json` | 探讨记录 | 候选与保存 |
| `verification-record.schema.json` | 理解验证记录（属于第 7 类问答记录） | 候选与保存 |
| `knowledge-recording.schema.json` | 知识记录行为的候选包（不是正式记录） | 候选 |
| `knowledge-note.schema.json` | 知识笔记 | 保存 |
| `knowledge-point.schema.json` | 知识点 | 保存 |
| `chat-state.schema.json` | 学习会话的运行状态（不是正式记录） | 保存与恢复时校验 |
| `retrieval-result.schema.json` | 单条检索结果 | 仅定义，见 [设计草案](../docs/design/retrieval-contract.md) |
| `retrieval-response.schema.json` | 整次检索响应 | 仅定义 |
| `retrieval-chunk.schema.json` | 可追溯的检索片段 | 仅定义，见 [切块草案](../docs/design/chunking.md) |

`examples/` 中是检索契约的**合成**样例，不是真实数据。检索 Schema 之间的跨文件引用通过本地注册表解析，不联网下载。

个人画像没有独立的 Schema，由 `memory/profile.py` 检查必要字段；知识框架目前是纯文本，没有节点结构。

## 论文与论文内容

- **论文**：`id` 稳定不变，按 `sha256` 去重，`pdf_path` 指向归档后的 PDF。`status`、`page_count`、`error`、`active_run_id` 描述解析情况；时间与 `revision` 由程序维护。
- **论文内容**：`paper_id` 关联论文，`parse_run_id` 标识解析版本。`pages` 保存逐页文本，`blocks` 保存内容块的文本与位置；坐标按 `bbox.coord_origin` 解释，不假定原点在左上角。`parse` 保存解析工具的元信息，`limitations` 写明提取限制。
- 没有逐页文本的内容版本用 `pages_status` 明确标记；`pages` 为空不代表论文没有正文。

## 学习笔记

**planning**：`part=planning`、`goal`、`materials`（成对的 `paper_id` 与 `paper_content_id`，后者即实际的 `parse_run_id`）、`plan`（每步是 `behavior` 与 `description`）。程序在提交时检查：材料是当前解析版本；行为在允许范围内；包含 `verification`。

**result**：`part=result`、`plan_id`、`goal_achieved`、`reason`、`question_ids`、`verification_record_id`、`changes`。

- `goal_achieved` 取自已保存的验证记录，模型只提供 `reason`。
- `question_ids` 必须是实际提过的题号；未通过时必须覆盖所有没有答对的题。
- `changes` 每项为 `object_type`、`object_id`、`action`、`description`，由程序根据已关联的记录汇总：使用的材料和复用的知识点记为 `used`，新建的记录记为 `created`。目前没有修改记录的功能，所以不会出现 `modified`。

每版规划和每轮结果单独保存，不覆盖旧文件。同一次学习的版本关系（`study_id`、`revision`、`previous_plan_id`）保存在运行状态中，下一版规划保留原目标不变。

## 行为记录与来源

正式行为记录都有 `schema_version`、`id`、`run_id`、`paper_id`、`paper_content_id`、`created_at`、`content`；属于某次学习时，程序还会加上 `plan_id`。阅读、问答、探讨记录附带由程序写入的真实对话 `messages`；模型不能分配编号，也不能写入用户发言。

`sources` 中每项包含：论文编号、解析版本、页码、可选的 `block_id` 和连续原文 `quote`。引用的页面必须是本次提供过或读取过的页，程序还会检查原文确实出现在该位置。核对通过只说明原文位置存在，不说明模型的解释正确。

知识笔记和新建的知识点初始状态为 `unverified`。名称或唯一别名匹配时复用已有知识点，不做语义去重。

## 理解验证

`content` 包含：`plan_id`、原样复制的 `goal`、逐题 `evaluations`、总体 `assessment`、`summary`、`sources`、`unresolved_questions`。

每项 evaluation 包含 `question_id`、`assessment`（correct / partial / incorrect / insufficient_evidence）、`answer_quote`、`reference_answer`、`feedback`。`answer_quote` 是判断所依据的用户原话：

- 判为 correct、partial 或 incorrect 时必须非空，并且能在用户对该题的回复中找到。用户在该题提出之后的所有回复都算，包括澄清后的回答。
- 用户没有回答的题只能判为 `insufficient_evidence`，此时可以为空。

`verification_questions` 由程序保存实际的题号、问题、目标、原始回复，以及可选的 `asked_at`（提问时在 `messages` 中的位置）。一次回复回答多题时，每题都保存这次回复的完整原文。

以下情况会被拒绝：没有真实回答、漏评或重复评题、判分依据找不到、有题目未答对却整体通过。语义上判得对不对，仍取决于模型。

## 版本与兼容

- 已有的 UUID 编号和旧记录不强制迁移。论文与论文内容的 `schema_version` 可以省略，以兼容旧文件；行为记录当前为版本 1；学习笔记用 `part` 区分两部分。
- 新增的必填字段（如 `answer_quote`）对旧记录不追溯：旧验证记录只在被重新校验时（例如对旧会话再次复盘）才会受影响。
- 修改字段时，需要同步更新工具定义、行为说明、程序校验和测试，必要时提供迁移。
