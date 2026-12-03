# data 目录

本机数据目录，由 `paper-agent init` 或首次启动创建。除本说明外，这里的内容都不纳入版本管理，也不会进入发布包。目录里包含论文、个人画像和对话，请当作私人数据保管；备份或迁移时复制整个目录。

## 正式学习成果：`results/`

| 目录 | 内容 |
|---|---|
| `1profile/` | `current.json`：个人画像，学习中只读 |
| `2knowledgeframework/` | `knowledge.txt`：知识框架文本，学习中只读 |
| `3learningnotes/` | `planning_<id>.json`：规划；`<plan_id>.<verification_run_id>.result.json`：每轮复盘结果 |
| `4papers/` | `paper_<id>.json`：论文登记、来源、哈希、解析状态与当前版本 |
| `5papercontents/` | `paper_<id>/parse_<id>.json`：一个解析版本的逐页正文、内容块、坐标与工具信息 |
| `6readingrecords/` | `read_<id>.json`：阅读记录 |
| `7qarecords/` | `qa_<id>.json`：普通问答；`verify_<id>.json`：理解验证 |
| `8discussionrecords/` | `discussion_<id>.json`：探讨记录 |
| `9knowledgenotes/` | `note_<id>.json`：知识笔记，关联知识点，初始为未验证 |
| `10knowledgepoints/` | `concept_<id>.json`：知识点（名称、别名、分类）；存在不代表已经掌握 |

属于某次学习的记录带有 `plan_id`；单独运行、没有关联规划的记录不会被计入学习结果。字段说明见 [schemas/README.md](../schemas/README.md)。

## 材料与运行数据

| 目录 | 内容 |
|---|---|
| `papers/` | 导入时复制的原始 PDF（`paper_<id>.pdf`） |
| `artifacts/docling/` | Docling 的原始输出（`docling.json`、`document.md`），按论文与解析版本存放 |
| `artifacts/exports/` | `export` 命令导出的可读副本 |
| `runs/chats/` | `chat_<id>/state.json`：学习会话的阶段、输入、调用计数与恢复点；`selection-N.json`：调度响应；`.active.lock`：进程锁 |
| `runs/planning/` | 每版规划的指令、上下文、工具历史与模型响应 |
| `runs/behaviors/` | 每个行为的真实对话、工具历史与候选记录（候选不是正式成果） |
| `runs/reviews/` | 复盘的输入、模型响应、结果路径与下一版规划引用 |
| `runs/learning/` | 按 `study_id` 记录整次学习的结束状态 |
| `runs/desktop/` | 桌面界面数据（聊天标题、文件夹、展示历史）与界面锁 |
| `logs/model-usage.jsonl` | 每次模型调用的状态、token、耗时与错误（不含密钥和提示词正文） |

## 约定

- 所有编号均为 UUID，由程序生成，之后不再改变；规划和结果每版单独保存，不覆盖旧文件。
- 同一数据目录同时只允许一个学习会话写入；不要同时运行单项排查命令。
- 单个文件采用原子写入；批量写入出错时删除本批新建的文件。没有断电级的多文件事务保证。
- 记录中可能包含导入时的绝对路径。跨目录迁移已有数据，目前没有自动修复工具。
