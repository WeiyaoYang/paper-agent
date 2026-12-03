# 设计草案

这里存放**尚未实现**的功能设计。文中描述的是计划中的约定，不代表程序已具备相应功能；当前能力以 [README](../../README.md) 和 [架构说明](../architecture.md) 为准。

| 文档 | 内容 | 状态 |
|---|---|---|
| [rag.md](rag.md) | 检索增强（RAG）：十类信息的用途、检索范围、通过学习笔记扩展关联 | 约定已确认，未实现 |
| [retrieval-contract.md](retrieval-contract.md) | 单条检索结果与整次检索响应的数据契约 | Schema 与合成样例已定义，未接入 |
| [chunking.md](chunking.md) | 检索片段的切块单位、边界、编号与变化处理 | 草案，未实现切块器 |

相关 Schema：`schemas/retrieval-result.schema.json`、`schemas/retrieval-response.schema.json`、`schemas/retrieval-chunk.schema.json`。合成样例在 `schemas/examples/`，契约测试为 `tests/test_retrieval_contract.py`、`tests/test_chunk_contract.py`。
