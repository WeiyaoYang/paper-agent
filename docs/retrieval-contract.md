# 统一检索结果结构

日期：2026-10-28。状态：Schema 与合成样例已定义；尚未接入 Agent 或检索器。信息用途遵循 [RAG 设计约定](rag-design.md)。本文不新增第十一类正式信息，不改变现有记录，不指定数据库、切块或向量模型。

## 两层结构

- `schemas/retrieval-result.schema.json`：一条结果的内容、身份、来源、用途与被找到的原因。
- `schemas/retrieval-response.schema.json`：原问题、搜索表达、实际范围、执行情况和结果列表。
- `schemas/examples/retrieval-response.json`：两路直接命中后，沿学习笔记找到历史用户回答的合成示例。
- `schemas/examples/retrieval-partial-response.json`：语义检索失败、关键词无结果的合成示例，不能据此推断材料不存在。

Schema 的 `$id` 仅作为本地引用标识，不是需要访问的网站。跨文件引用必须由程序提供本地注册表解析；测试不访问网络。版本为 schema_version=1。

## 单条结果

下表列出的顶层字段均必填。未知内容以规定的 null、unknown 或空列表表达，不能为通过校验编造内容。

| 字段 | 含义及约束 |
|---|---|
| result_id | 本次返回中的结果标识，程序生成；不替代正式记录编号 |
| fragment_id | 该记录版本内片段的稳定标识，程序生成；具体构造方式待切块设计确定 |
| title、text | 非空标题及文本片段；标题没有原始标题时可由程序按记录类型构造，不能冒充论文标题 |
| text_kind | verbatim_excerpt 表示复制自原记录；derived_summary 表示派生摘要。笔记原文依然是笔记，不能称为论文原话 |
| origin | 材料本身的位置，见下文 |
| attribution | 内容由谁提出：paper_author/user/model/program/unknown；name 不知道时填 null。不要把整份问答记录一律归给用户；混合内容保留各方身份或拆分片段 |
| source_refs | 内容引用或派生的来源，未知时空列表；每项说明 cites/derived_from/quotes 关系及具体 origin，不是本次论点的支持/反对标签 |
| allowed_uses | 此结果允许承担的用途：direct_context/content_evidence/learning_history/navigation。由信息用途政策确定，不是模型任意授权 |
| verification | 来源核查、内容核查、学习验证分别表达 |
| version_status | current/historical/superseded/unknown；未知不能直接当 current |
| retrieval | 直接或关联命中、实际方法、扩展路径与可选的计算分数 |

### 原记录定位与内容依据分开

origin 包含：

- record：object_type、record_id、version。十类类型使用 snake_case 标识；已有记录没有显式版本时 version=null，不强行迁移。个人画像用 profile_id；学习规划用 plan_id；没有独立 id 的结果文件需以可定位的既有文件键标识并在解析层处理，不能假装已有正式 id 字段。
- content_pointer：指向实际记录字段的 JSON Pointer，如 `/content/content`、`/messages/1/text`；不适用时 null。它不是任意文件系统路径。
- paper_location：仅当该 origin 本身是 paper_content 时填写 paper_id、paper_content_id、pdf_page 和可空 block_id，其他类型必须为 null。paper_content_id 继续使用实际 parse_run_id，页码从 1 开始。

例如：知识笔记自己的位置放 origin；被它引用的论文第 4 页放 source_refs。引文位置存在、或 note 文本逐字匹配，不意味着笔记内容已经正确。记录文件路径由后续解析层根据类型和编号定位，不把绝对路径当成检索接口。

### 核查状态

verification 包含：

- source_status：unknown/unchecked/located/quote_matched/invalid，分别表示未知、未检查、定位成功、引文核对成功或核查无效。不能仅因记录带着 sources 就填 quote_matched。
- content_status：unknown/unverified/reviewed/disputed。reviewed 只表示有核查记录，不承诺真理；reviewed/disputed 必须提供 evidence_refs。核查依据的真实性仍需程序验证。
- evidence_refs：核查记录或材料的定位，未知时空列表。
- learning_assessments：可追溯的学习验证列表，每项包含当时 goal、passed/needs_more_learning/unknown，以及评价记录定位。没有对应验证时空列表；不能因学习通过就自动升级 content_status。

### 检索来路与分数

retrieval.kind 为 direct 或 related：

- direct：methods 至少一种 keyword/semantic，表示实际运行并命中的方法。重复方法去重。
- related：methods 为空，expansion_paths 至少一项，避免把关联扩展冒充语义直接命中。
- 每条扩展路径包含 seed_result_id 与恰好三个 record 引用：种子记录 → learning_note → 目标记录。只表示同次学习的关联，不表示证据相互支持。若多个路径指向同一片段，应合并到一条结果。
- scores 可为空；实际计算时每项必须包含 method、metric、value。关键词、向量、重排、融合分数不直接互相比大小，不表示事实可信度，不规定向量分数一定在 0～1。
- final_rank 可为 null；非空时为从 1 开始的最终顺序。不要虚构未计算的分数。

当前仅规定一层扩展的返回形状。关联反查和筛选仍未实现；片段同时直接命中和沿路径关联时以 direct 表示，并可保留已有路径。

## 本次检索响应

顶层均必填：schema_version、retrieval_id、task、query、scope、status、steps、results、truncation、coverage_limitations。

- task：concept/argument/learning_history/resume。resume 仍要求精确定位会话；本 Schema 不让相似度搜索替代状态恢复。
- query.original：真实原问题；query.searches：实际搜索表达及其 purpose（concept/support/oppose/limits/related/history）。purpose 表示检索意图，不表示已经找到支持或反对证据。
- scope：实际检查的 object_types、paper_ids、version_policy、content_policy、allowed_uses。paper_ids=[] 表示未额外限制论文，不是查了零篇；version_policy 为 current_only/include_history；content_policy 为 include_unverified/reviewed_only/exclude_disputed。reviewed_only 不表示只查绝对正确的内容。
- status：complete/partial/failed。complete 仅说明本次约定检索步骤执行完整，不保证找到全部相关材料。
- steps：keyword/semantic/relation_expansion/rerank 的执行状态 success/partial/failed/skipped，结果数可未知。非 success 必须说明 reason，不能把失败写成成功且零结果。
- results：可为空。关键词和语义都成功但无结果，与某一路失败时无结果，是不同情况。
- truncation：是否因预算等原因截断，truncated=true 必须给出非空原因。
- coverage_limitations：未覆盖、降级、历史版本或其他限制；无已知额外限制时空列表，不能据此宣称覆盖整个知识库。

论点的支持、反对、限制条件、仅相关及判断理由，留给后续证据分析结构。原始结果拒绝 stance 和 confidence 等未约定字段。

## Schema 之外仍需程序检查

Schema 只检查形状和部分条件，以下需要后续检索代码实施，当前没有实现：

1. 结果编号唯一，片段和版本存在，JSON Pointer、页码、内容块对应真实材料；内容没有伪造。
2. 扩展 seed_result_id 能追到实际直接命中；路径首尾与种子和目标一致，学习笔记确实引用它们。种子被裁掉时仍应保留可追溯的内部检索轨迹。
3. 所有结果（包括扩展结果）符合实际范围和用途规则，历史或未核查内容没有被隐式升级。
4. 引文匹配、核查依据和学习验证真实存在；作者身份与具体文本一致。
5. 重复依据不算独立证据，分数来自真实计算，排名与结果列表一致。
6. 总体 complete/partial/failed 与各步骤、截断及降级情况一致，失败原因同时反映在覆盖限制中。

## 下一步

讨论切块与索引输入：不同信息类别按什么单位检索、如何保留原文上下文，以及中文提问如何匹配英文材料。本文不选择向量模型、数据库或评估参数，也不新增运行中的上下文拼接。
