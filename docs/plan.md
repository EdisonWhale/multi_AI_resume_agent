
## 目标（Product / Backend Scope）

* 后端核心：一个 **LangGraph master agent** 编排多子 agent 流程，实现：

  1. 用户上传（PDF/DOCX/TXT/图片）或上传 JSON-Resume；
  2. 解析成结构化 JSON（JSON-Resume schema）；
  3. （可选）从职位 URL/粘贴的 JD 抓取 & 清洗；
  4. ATS 匹配评分（可解释分项）与 gap 列表（缺失技能/关键词）；
  5. HR 审阅（招聘者视角）建议；
  6. 针对每个 bullet 输出 rewrite variants（2–3 个）与 JSONPatch；
  7. 事实一致性校验/待用户确认项（避免 hallucination）；
  8. 格式/风格统一、导出（PDF/DOCX/JSON）；
  9. 全流程可回放、审计、追踪与指标（用户接受率、分数提升等）。

---

# 一、总体架构（后端优先）

ASCII 总览（后端）：

```
[User] --> Upload Resume / Paste JD
   |
   v
[API (FastAPI)]  <-- simple frontend calls
   |
   v
[LangGraph Orchestrator (Master Agent)]  <-- main controller node
   |-- Parsing Agent (unstructured, pdfminer, pytesseract)
   |-- PII/Normalization Agent (Presidio-like)
   |-- JD Fetcher/Cleaner (trafilatura/extruct)
   |-- ATS Matching Agent (BM25 + embedding + reranker; Qdrant)
   |-- HR Review Agent (LLM)
   |-- Rewrite Agent (LLM) -> returns JSONPatch
   |-- Consistency/FactCheck Agent (LLM + rules)
   |-- Style Agent (LLM / rules)
   |-- Export Agent (JSONResume -> PDF/DOCX)
   |
   +--> Observability (Langfuse/OpenTelemetry) / Logging / Metrics
   +--> Data Stores: Postgres (versions/patches), Qdrant (vectors), S3 (files)
```

* 推荐后端技术（主干）：

  * Web API：FastAPI（轻量、异步）
  * Orchestration：LangGraph（Master + agent nodes），用于有状态、可回放、human-in-loop 的多 Agent 流程。([GitHub][1], [Langchain][2])
  * 文档解析：Unstructured（PDF/DOCX/HTML分段 + OCR 支持）。([Unstructured][4])
  * 向量数据库：Qdrant 或 Weaviate（可扩展的向量检索，支持 hybrid 搜索）。([Qdrant][5], [Weaviate Documentation][8])
  * 数据库：PostgreSQL（版本、索引、事务）；Redis（cache / lock）；S3（对象存储）
  * 模型/LLM：初期可用 OpenAI gpt-5
  * Observability：Langfuse（LLM tracing）+ OpenTelemetry + Prometheus + Grafana；错误监控使用 Sentry。([Langfuse][6], [OpenTelemetry][11])
---

# 二、关键设计 — Agent 划分与契约（每个 node 细节）

> 下面每个 Agent 我都列出：职责、输入/输出 JSON schema、工具依赖、提示词/规则、失败策略（重试/回滚）、需要的人审环节。

## A. Master Agent（Orchestrator）

* **职责**：接收用户事件（上传/粘贴JD/对话指令），维护流程状态（state machine），分派/监听子 Agent，收集中间证据（evidence），向前端返回可交互的“步骤视图/trace”。
* **实现要点**：

  * 使用 LangGraph 来建图（节点 = 子 Agent），每个节点有入参/出参，允许手动暂停（等待用户确认）。LangGraph 的多 agent、handoff 模式非常适合此类场景。([Langchain][2])
  * State model 示例： `PENDING -> PARSING -> NORMALIZE -> ATS_MATCH -> HR_REVIEW -> REWRITE -> FACT_CHECK -> STYLE -> READY`（中途可回退）。
  * Trace 存储：每次 Agent 调用的 request/response/工具调用计入 trace（存 Langfuse 或自建日志）。([Langfuse][6])

### Master Agent API（伪端点）

* `POST /start-workflow`  body: `{resume_file_id, job_url?, user_prefs}` 返回 `workflow_id`
* `GET /workflow/{id}` → 状态 + traces + suggested patches
* `POST /workflow/{id}/apply_patch` → apply JSONPatch（返回 new version id）

---

## B. Parsing Agent

* **职责**：将上传文件（PDF/DOCX/TXT/图片）转换为结构化 JSON-Resume（sections + bullets + metadata），并返回段落位置信息（用于左栏高亮）。
* **输入**：文件 reference 或 raw text。
* **输出**：

```json
{ "resume_id":"...", "schema_version":"jsonresume:v1","sections":[{"id":"work_0","title":"Work Experience","items":[{"id":"work_0_item_0","company":"ACME","position":"SWE","dates":"2023-2024","bullets":[{"id":"b0","text":"Built a web app..."}]}]}], "warnings": []}
```

* **工具**：Unstructured（分段、保持位置信息），PyMuPDF/pdfminer for fallback，Tesseract for OCR。([Unstructured][4], [PyMuPDF][12])
* **Notes**：务必保存 mapping：`file_page/coords ↔ resume_section_id`，便于 UI “点击评分证据即跳转定位”。

---

## C. PII/Normalization Agent

* **职责**：检测并（可选）遮盖敏感字段（生日、照片、家庭状况、详细地址、SSN）；将简历实体（公司、职称、技能）标准化（同义词）。
* **输出**：

```json
{ "flags":[{"type":"PII","span":"DOB","action":"mask_suggest","confidence":0.98}], "normalized_skills":["python","react","aws"] }
```

* **工具**：微软 Presidio风格 PII 检测（可自建规则）。

---

## D. JD Fetcher / Cleaner Agent

* **职责**：当用户给 URL（或复制 JD 文本）时抓取并提取结构化 JobPosting（优先 JSON-LD / schema.org），清洗 boilerplate。
* **工具**：extruct (extract json-ld/microdata)、trafilatura（正文抽取）、Playwright（必要时进行 JS 渲染），并必须遵守站点 ToS 与用户授权。([Trafilatura][13])
* **输出**：

```json
{ "title":"Software Engineer","raw_text":"...","requirements":["Kubernetes","TypeScript"], "nice_to_have":["gRPC"] }
```

---

## E. ATS Matching Agent

* **职责**：产出可解释的 `ats_report`：总体 score、subscores（keyword\_coverage、semantic\_match、impact\_quantification、seniority\_fit）、缺口列表（top\_gaps）和 evidence（resume\_spans ↔ jd\_spans）。
* **实现细节**：

  * **Baseline**：关键词 + BM25（快速、可解释）。
  * **语义增强**：分段 chunk → Embedding → 向量相似检索（Qdrant 或 Weaviate），然后用 reranker（cross-encoder）重排序，最后合并 BM25 与 embedding 得到 hybrid score。([Qdrant][5], [Weaviate Documentation][8])
  * **向量模型**：OpenAI embeddings (text-embedding-3-large) 或本地 sentence-transformers（视成本与隐私策略）。([OpenAI Platform][14])
* **输出（示例）**：

```json
{
 "overall":78,
 "subscores":{"keyword_coverage":82,"semantic_match":74,"impact_quantification":65},
 "top_gaps":[{"skill":"Kubernetes","importance":"high","evidence":["JD.paragraph2","work_1.bullet3"]}]
}
```

---

## F. HR Review Agent

* **职责**：用 LLM 模拟招聘者给出“问题清单（why）+ 优先改进项（how）+ 示例改写（1-2）”，并给每条建议一个优先级（1..5）。
* **提示词（模板）**（精简示例）：

> “你是资深招聘经理（SWE）… 阅读下面的 JD 和候选人工作经历，请列出 **3 条最优先修改项**，每条给出：问题（为什么会影响面试）、推荐修改（如何改写）、示例改写（1 个简洁 bullet）。不要凭空编造数字，如需量化请要求用户确认。”

* **输出**：`{issues:[{id,why,how,example}], follow_up_questions:[]}`

---

## G. Rewrite Agent

* **职责**：对每个 bullet 生成 N 个候选改写（默认 N=3），输出 `patch`（JSONPatch）并附带 `added_keywords`、`suggested_metrics`与`rationale`，但**不直接改变原数据**，必须用户 accept。
* **输出（示例）**：

```json
{ "bullet_id":"work_1.bullets[3]", "variants":[{"text":"...","added_keywords":["Kubernetes"],"suggested_metrics":["Reduced p95 latency by 30%"]}], "jsonpatch":[{"op":"replace","path":"/sections/..../bullets/3","value":"..."}] }
```

* **Guardrail**：LLM 不可自行捏造指标；若生成量化指标须标注“需要用户确认”并在 FactCheck 中标红。

---

## H. Consistency / FactCheck Agent

* **职责**：比较原 bullet 与改写，找出时间冲突、技术不一致、夸大声明（如“1000x”之类），并标注需要用户确认项。
* **实现**：结合规则（日期解析/实体一致性）+ LLM 检查（说明理由）。
* **输出**：`{is_consistent:bool, issues:[{type,detail,evidence}]}`

---

## I. Style / Export Agent

* **职责**：统一语态/时态/拼写（美式/英式）、生成最终 JSONResume，并导出 PDF/DOCX（WeasyPrint/wkhtmltopdf/LibreOffice headless）。
* **输出**：可下载文件 + 新版本记录。

---

# 三、数据模型 & API（详细）

## 1) JSON 模式（关键片段）

* 使用 **JSON Resume schema** 作为内部 canonical（方便 Reactive-Resume 前端直接导入/导出）。([JSON Resume][7])

简化 `resume`（核心）：

```json
{
 "id":"resume_123",
 "meta":{"owner_id":"user_1","created_at":"..."},
 "basics":{"name":"Alice","email":"..."},
 "work":[
  {"id":"w0","company":"ACME","position":"SWE","startDate":"2022-01","endDate":"2024-01","highlights":[{"id":"b0","text":"Built X..."}]}
 ]
}
```

## 2) Postgres Schema（建议）

* `users (id, email, prefs, created_at)`
* `resumes (id, owner_id, current_version_id, created_at)`
* `resume_versions (id, resume_id, json_resume, source_file_id, created_at, created_by)`
* `patches (id, resume_version_id, patch_json, created_by, applied, created_at)`
* `jobs (id, url, job_json, fetched_at)`
* `matches (id, resume_version_id, job_id, ats_report_json, created_at)`

## 3) Key endpoints（FastAPI）

* `POST /upload` → 保存文件、触发 parse（返回 resume\_version\_id）
* `POST /analyze` → 开始完整 workflow（resume\_version\_id, job\_url?） 返回 workflow\_id
* `GET /workflow/{id}/status` → 状态 + traces
* `GET /resume/{id}/versions` → 历史版本列表
* `POST /resume/{id}/apply_patch` → apply jsonpatch (requires authentication)
* `GET /export/{resume_version_id}?format=pdf|docx|json`

---

# 四、匹配 & 评分算法（实现细节）

## 合成评分思路（可调权重）

`overall = 0.35*keyword + 0.30*semantic + 0.15*quant + 0.10*seniority + 0.10*hard_requirements`

* **Keyword coverage (35%)**：用 BM25 / keyword exact match，带同义词表（TypeScript ↔ TS）。
* **Semantic match (30%)**：embedding similarity (chunk-level) + reranker cross-encoder（用于微排序）。([OpenAI Platform][14], [LangChain][15])
* **Quant (15%)**：检测每条 bullet 的数量指标密度（数字 / % / scale）。
* **Seniority (10%)**：经验长度/职位级别匹配（规则）。
* **Hard req (10%)**：JD 中必备项（若缺一即重罚）。

**证据结构**：每项 subscore 都返回证据列表（`{resume_span, jd_span, score}`），用于 UI 高亮与用户信任。

**实现步骤**：

1. Chunk resume bullets → index BM25 + embeddings to Qdrant (payload: resume\_id, bullet\_id, text).
2. Clean JD → extract keywords + required/nice lists.
3. Query BM25 + embedding search → merge top results → rerank.
4. Compute coverages + missing\_keywords → build `ats_report`.

---

# 五、Prompt / 输出规范（示例）

> 统一输出 Schema（所有 LLM agent 都必须返回结构化 JSON）

### Rewrite Agent Prompt（模板）

```
System: You are a resume rewrite assistant. Do NOT fabricate facts. If numbers are not present, mark suggested metrics as "must_confirm".
User Context: {JD_summary}
Original bullet: "{bullet_text}"
Missing keywords: {missing_keywords}
Goal: produce 2-3 variants. Each variant should include {text, added_keywords[], suggested_metrics[], rationale}.
Output JSON only.
```

### HR Review Prompt（模板）

```
System: You are a senior recruiter for {role_company}. Evaluate candidate resume.
Input: resume_section / ats_report
Output JSON: {issues:[{id,why,how,example}], follow_up_questions:[]}
```

---

# 六、日志 / 观测 & Debugging（必须有）

要点：**每次 LLM 调用/工具调用/DB 操作都要可回放**。

* 使用 **Langfuse** 做 LLM 调用 tracing（记录 prompt, response, tokens, cost, model, tool calls）。Langfuse 专为 LLM 应用可观测性设计，适合记录 agent trajectories。([Langfuse][6])
* 使用 **OpenTelemetry** 将 traces/metrics 发到 collector（再由 Grafana/Langfuse/Splunk 等展示）。([OpenTelemetry][11])
* 错误与异常：Sentry（捕获崩溃/超时/异常 context）。([Sentry][16])

**需要记录的事件（trace schema）**：

* `workflow.start {workflow_id, user_id, resume_id}`
* `agent.call {agent_name, input_hash, model, prompt_hash, start_ts, end_ts, tokens_in, tokens_out, cost}`
* `tool.call {tool_name, args, success, duration}`
* `patch.suggested {patch_id, confidence, evidence}`


---

# 十一、开发里程碑（建议、可调整）

1. **Week 0–2：MVP Backend**

   * FastAPI 文件上传 + Unstructured parse → JSON resume
   * Simple ATS (BM25) + basic rewrite via OpenAI prompt（返回 patches）
   * Postgres + S3 + vector DB skeleton
   * Simple Next.js demo UI（左简历，右Chat）
2. **Week 3–5：LangGraph 编排 + 人审门**

   * LangGraph 守护 Master+子 Agent（Parsing, ATS, Rewrite）
   * Trace + Langfuse 集成
3. **Week 6–9：语义匹配 + reranker + Consistency Guard**

   * Embedding pipeline → Qdrant + reranker
   * FactCheck agent + followup Qs
   * Policy/PII masking
4. **Week 10–14：稳定化 & Prod**

   * k8s 部署、监控告警、CI/CD
   * 文档、SLA、数据 retention

---

# 十二、示例 LangGraph 节点伪代码（Python风格、概念级）

```py
# 伪代码 — 概念示意，不完全等同于真实 LangGraph API
from langgraph import Graph, Node

graph = Graph(name="resume_agent_workflow")

@graph.node("parse")
def parse_node(ctx, file_id):
    parsed = call_parse_service(file_id)
    ctx.set("resume_json", parsed)
    return "normalize"

@graph.node("normalize")
def normalize_node(ctx):
    resume = ctx.get("resume_json")
    normalized = normalize_resume(resume)
    ctx.set("resume_json", normalized)
    return "ats_match"

@graph.node("ats_match")
def ats_node(ctx, job_text=None):
    resume = ctx.get("resume_json")
    job = ctx.get("job_text") or job_text
    ats_report = call_ats_service(resume, job)
    ctx.set("ats_report", ats_report)
    return "hr_review"

@graph.node("hr_review")
def hr_review_node(ctx):
    resume, ats = ctx.get_many("resume_json","ats_report")
    hr_suggestions = call_hr_llm(resume, ats)
    ctx.set("hr_suggestions", hr_suggestions)
    return "rewrite"

@graph.node("rewrite", wait_for_user=True)  # pause for user acceptance
def rewrite_node(ctx):
    resume = ctx.get("resume_json")
    suggestions = ctx.get("hr_suggestions")
    patches = call_rewrite_llm(resume, suggestions)
    ctx.set("patches", patches)
    # graph can pause here and wait for frontend user accept/modify
    return "fact_check"
```

（真实实现要按 LangGraph 的 SDK / server API 写法实现，示例用于说明 dataflow。）([GitHub][17])

---

# 十三、交付物（我可以直接给你的）

如果你想，我可以立刻把下面这些交付物之一生成给你（选项）：

1. **后端骨架代码**（FastAPI + LangGraph skeleton + endpoints + Postgres models + Qdrant wiring）
2. **LangGraph 流程定义**（每个节点的真实代码模版，可直接运行）
3. **完整 README + 部署脚本（Docker Compose + k8s Helm）**
4. **示例 prompts 文件与自动化测试用例**
5. **Observability 方案脚本（Langfuse + OpenTelemetry instrumentations）**

（你想要哪一项我直接生成第 1 个 / 2 个 / … 的代码样板即可 — 我可以把最小可运行的后端骨架直接写出来。）

---

# 关键引用（快速回顾）

* LangGraph：状态化多 Agent 编排框架（官方 GitHub / 文档）。([GitHub][1], [Langchain][2])
* Model Context Protocol (MCP)：标准化工具/数据接入协议（建议生产期把 parser / fetcher / exporter 抽成 MCP tools）。([Model Context Protocol][3])
* Unstructured：生产级文档解析（PDF/DOCX/OCR）工具。([Unstructured][4])
* Resume-Matcher：已有开源 ATS / 匹配实现可参考（特征工程思路）。([GitHub][18])
* Qdrant：适合大规模向量检索的向量数据库（hybrid/search）。([Qdrant][5])
* Langfuse：LLM 调用 & agent trace / 可观测性平台（自托管或 SaaS）。([Langfuse][6])
* JSON Resume：建议采用的 canonical resume schema（便于前端互操作）。([JSON Resume][7])

---
[1]: https://github.com/langchain-ai/langgraph?utm_source=chatgpt.com "langchain-ai/langgraph: Build resilient language agents as ..."
[2]: https://langchain-ai.github.io/langgraph/concepts/multi_agent/?utm_source=chatgpt.com "LangGraph Multi-Agent Systems - Overview"
[3]: https://modelcontextprotocol.io/specification/2025-03-26?utm_source=chatgpt.com "Specification"
[4]: https://docs.unstructured.io/open-source/introduction/quick-start?utm_source=chatgpt.com "Quickstart"
[5]: https://qdrant.tech/documentation/?utm_source=chatgpt.com "Qdrant Documentation"
[6]: https://langfuse.com/docs/tracing?utm_source=chatgpt.com "LLM Observability & Application Tracing (open source)"
[7]: https://jsonresume.org/?utm_source=chatgpt.com "JSON Resume"
[8]: https://docs.weaviate.io/weaviate/search?utm_source=chatgpt.com "Search | Weaviate Documentation"
[9]: https://docs.anthropic.com/en/home?utm_source=chatgpt.com "Anthropic API"
[10]: https://ollama.com/?utm_source=chatgpt.com "Ollama"
[11]: https://opentelemetry.io/docs/languages/python/?utm_source=chatgpt.com "Python"
[12]: https://pymupdf.readthedocs.io/?utm_source=chatgpt.com "PyMuPDF 1.26.3 documentation"
[13]: https://trafilatura.readthedocs.io/en/latest/corefunctions.html?utm_source=chatgpt.com "Core functions — Trafilatura 2.0.0 documentation"
[14]: https://platform.openai.com/docs/models/text-embedding-3-large?utm_source=chatgpt.com "Model - OpenAI API"
[15]: https://python.langchain.com/docs/integrations/vectorstores/qdrant/?utm_source=chatgpt.com "Qdrant - ️ LangChain"
[16]: https://sentry.io/for/python/?utm_source=chatgpt.com "Python Error Tracking and Performance Monitoring"
[17]: https://github.com/langchain-ai/langgraph-example?utm_source=chatgpt.com "langchain-ai/langgraph-example"
[18]: https://github.com/srbhr/Resume-Matcher?utm_source=chatgpt.com "srbhr/Resume-Matcher"
