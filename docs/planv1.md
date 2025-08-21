

# AI 简历优化多智能体代理（Multi-Agent）开发文档 · v1.1

## 改动概览（相对你 v1.0 的校正）

* ✅ **单一对话入口**：推荐把**多轮对话统一到 `/threads/{id}/chat`**，其他路由只做“线程管理/HITL/导出/调试”。
* ✅ **上传策略统一**：支持在 `/chat` 里直接携带 `attachments`（纯文本或文件已转文本）；也可保留单独 `/uploads` 路由，二选一保持一致。
* ✅ **ThreadState 字段统一**：将 `raw_jd` 统一为 `raw_jd_list`（可多 JD），并明确“配置型字段”和“中间产物”的读写边界。
* ✅ **Checkpoint 语义**：不是“神奇自动保存”，而是**配置了 checkpointer 后**在**每个节点/超步结束**做一次持久化（默认建议每节点后保存）。
* ✅ **确认流**：`/confirm` 请求体**不应为空**；需要显式提供“接受/编辑结果”，确保幂等处理。
* ✅ **路由命名统一**：导出建议用 `POST /threads/{id}/export`（而不是 `/export/resume`），保持以线程为中心的资源语义。

---

## 1. 目标与范围

* **目标**：支持**通用 bullet 润色**与\*\*（可选的）JD/ATS 定制优化**两条路；允许用户在会话过程中随时切换需求；全程支持**人类在环\*\*（HITL）确认。
* **非目标**：文档生成/存储外的协同编辑；富文本排版器（可后续接入）。

---

## 2. 总体架构（分层 & 数据流）

```
[Client / CLI / Swagger UI]
        │  REST (JSON/SSE)
        ▼
[FastAPI 接口层  ── /threads/{id}/chat 唯一对话入口]
        │
        ▼
[服务层 Service：意图识别+编排（Master Agent / Router）]
        │        ├─ 工具模式调用子Agent（Workers）
        │        └─ 统一读写 ThreadState + Checkpoint
        ▼
[LangGraph：Graph/Nodes/Edges/State/Checkpointer]
        │
        ▼
[持久化：PostgreSQL/SQLite（Checkpoints + Thread Meta）]
```

### 子Agent（Worker）清单

* **Resume Parser**（可选，若用户直接给 bullet 列表则跳过）：解析原始简历为 `resume_struct`。
* **JD Parser**（可选）：解析 JD → `jd_struct[]`。
* **ATS Matcher**（可选）：对齐 `resume_struct` 与 `jd_struct` → `match_report`。
* **Bullet Polisher**（必选）：无 JD 情形的一般润色。
* **Critic/QA**（推荐）：风格/一致性/重复度校验。
* **Formatter/Exporter**（必选）：生成 `final_resume`（JSON/可选 PDF）。

---

## 3. 线程状态（ThreadState）数据契约

> **原则**：**“必要最小化共享”**。节点仅读/写它需要的片段；每步后做 checkpoint。

```json
{
  "thread_id": "t_123",
  "messages": [ /*对话历史（可做摘要）*/ ],
  "user_profile": {
    "style": "concise|impact|formal",
    "language": "zh|en",
    "quantify": true,
    "tense": "past|present",
    "target_roles": ["SWE", "ML Engineer"]
  },
  "raw_resume": "纯文本或预处理后的结构",
  "raw_jd_list": ["JD 文本 1", "JD 文本 2"],

  "resume_struct": {/* 教育/经历/技能/量化线索 */},
  "jd_struct":     [/* 每个JD的must/plus/职责/关键词 */],
  "match_report":  {/* 覆盖率/缺口/建议 */},

  "bullets_draft": [/* 候选要点，含证据/评分/来源 */],
  "qa_findings":   {/* 重复/长度/语气/可读性分析 */},

  "final_resume": {/* 通用版 + 定制版（可多份） */},

  "status_flags": {
    "need_user_confirm": false,
    "ready_to_export": false,
    "last_intent": "bullet_point_refine|ats_match|help|other"
  },

  "audit_log": [
    {
      "step": "BulletPolisher",
      "input_hash": "…",
      "output_summary": "2 bullets",
      "token": {"prompt": 1024, "completion": 256},
      "time_ms": 420
    }
  ],

  "versions": {
    "prompt_pack": "1.3.0",
    "routing_policy": "0.4.2",
    "schema": "v1.1"
  }
}
```

---

## 4. API 设计（对话单入口 + 辅助路由）

### 4.1 对话入口（**唯一**）

**POST `/threads/{thread_id}/chat`**

**请求体（建议统一格式，便于后续扩展）**：

```json
{
  "message": "帮我把这段经历的 bullets 改好看：…",
  "attachments": {
    "resume_text": "Work Experience: …", 
    "jd_text": null
  },
  "options": {
    "stream": false,
    "force_intent": null, 
    "max_bullets": 5
  },
  "idempotency_key": "uuid-optional"
}
```

**响应**（非流）：

```json
{
  "response": "初版 bullets：\n1) …\n2) …",
  "next_action": "confirm_required|ready_to_export|awaiting_input",
  "state_deltas": {
    "bullets_draft": ["…","…"],
    "status_flags": {"need_user_confirm": true},
    "status_note": "进入HITL"
  }
}
```

> **流式（可选）**：若 `options.stream=true`，使用 **SSE** 返回增量 tokens + 阶段事件（如 `node_start/node_end/checkpoint_saved`）。
> **幂等**：若提供 `idempotency_key`，在服务层缓存最近一次完成结果，避免重复计费。

### 4.2 线程管理/HITL/导出/调试

* `POST /threads` → 创建线程，返回 `thread_id`
* `GET /threads/{id}` → 拉取当前 ThreadState（调试/状态面板）
* `POST /threads/{id}/confirm` → 人类在环确认/编辑

  ```json
  {
    "accept": [0,1],
    "edits": { "0": "改写版 bullet 文本" },
    "preferences": { "style": "impact", "quantify": true }
  }
  ```
* `POST /threads/{id}/export` → 导出最终简历（`format: json|pdf`）
* （可选）`GET /threads/{id}/audit` → 审计轨迹
* （可选）`DELETE /threads/{id}` → 合规删除

> 也可保留 `POST /threads/{id}/uploads/resume|jd` 作为**大文本/文件**上传的专用路由；但**强烈建议**：**在设计上把“用户语义输入”统一收敛到 `/chat`**，让 Master Agent 决定如何消费这些附件。

---

## 5. 对话系统与路由策略

### 5.1 意图识别（Router 输出契约）

* **输入**：用户 `message` + ThreadState 关键片段（是否已有 JD？是否已有 bullets？是否在 HITL？）
* **输出**：

```json
{
  "intent": "bullet_point_refine|ats_match|hitl|help|other",
  "confidence": 0.86,
  "tool_call": {
    "name": "BulletPolisher|ATSMatcher|JDParser|CriticQA|None",
    "args": { "scope": "work_experience", "bullets": ["…"], "max_bullets": 5 }
  },
  "notes": "未检测到JD，走通用润色"
}
```

> 若 `confidence < 阈值`，返回澄清问题；但**不要**把澄清留给用户自己判断，Router 应给出**最可能意图**与**下一步引导**。

### 5.2 有限状态机（FSM）建议

* **States**：`IDLE` → `PARSING` → `DRAFTING` → `HITL` → `QA` → `READY_TO_EXPORT` → `DONE`
* **Transitions**：

  * 无 JD → `DRAFTING(BulletPolisher)`；
  * 有 JD → `PARSING(JDParser)` → `MATCHING(ATS)` → `DRAFTING`；
  * 生成初稿 → `HITL`；
  * 用户确认 → `QA`（可选）→ `READY_TO_EXPORT`；
  * 导出 → `DONE`。
* **落实**：每个状态结束处做一次 **checkpoint**；异常时写 `error` 并提供**回滚到上个 checkpoint**的能力。

---

## 6. 真实多轮对话 & API 调用演示（含状态增量）

### 轮次 0｜创建线程

```
POST /threads → { "thread_id": "t_001" }
```

### 轮次 1｜用户发来简历 + 让润色 bullets

**请求**

```
POST /threads/t_001/chat
{
  "message": "帮我把这段经历的 bullets 改好：负责开发公司内部API，提高效率。",
  "attachments": { "resume_text": "Work Exp: …（可选）", "jd_text": null },
  "options": { "stream": false, "max_bullets": 3 }
}
```

**后台执行**

1. Router → `intent=bullet_point_refine`（缺 JD）
2. Worker: **BulletPolisher**（读取 `attachments.resume_text` 或直接用 `message` 片段）
3. 可选：**Critic/QA** 做长度/重复/语气校正
4. 写回：

   * `bullets_draft = ["Built REST APIs serving ~1.2M req/mo, cut p99 by 35%", "Standardized auth flow, reduced incident rate by 28%"]`
   * `status_flags.need_user_confirm = true`

**响应（含“状态增量”）**

```json
{
  "response": "给你两条候选：\n1) Built REST APIs…\n2) Standardized…\n勾选或编辑后我再定稿。",
  "next_action": "confirm_required",
  "state_deltas": {
    "bullets_draft": ["…","…"],
    "status_flags": {"need_user_confirm": true}
  }
}
```

### 轮次 2｜HITL：用户确认+微调

**请求**

```
POST /threads/t_001/confirm
{
  "accept": [0,1],
  "edits": { "0": "Built REST APIs handling 1.3M requests/mo; cut p99 35% via caching" },
  "preferences": { "style": "impact", "quantify": true }
}
```

**后台执行**

* 更新 `bullets_draft`（写历史 diff 到 `audit_log`）
* `user_profile.style = impact`
* `status_flags.need_user_confirm = false`
* `status_flags.ready_to_export = true`

**响应**

```json
{
  "status": "ok",
  "updated_state": {
    "status_flags": {"ready_to_export": true}
  }
}
```

### 轮次 3｜（可选）用户后来贴 JD，要求对齐

**请求**

```
POST /threads/t_001/chat
{
  "message": "我想投这个 JD（含分布式系统、K8s），请帮我对齐一下。",
  "attachments": { "jd_text": "…JD 原文…" }
}
```

**后台执行**

1. Router → `intent=ats_match`
2. **JD Parser** → `jd_struct`
3. **ATS Matcher** → `match_report`（缺“Distributed Systems/K8s”）
4. **BulletPolisher**（二次改写，覆盖缺口）
5. **Critic/QA**（可选） → `status_flags.need_user_confirm = true`

**响应**

```json
{
  "response": "基于JD，我在 bullets 中补强了分布式与K8s：\n1) Designed sharded API…\n2) Containerized…",
  "next_action": "confirm_required",
  "state_deltas": {
    "jd_struct": { "must": ["Distributed Systems", "K8s"], "…": "…" },
    "match_report": { "coverage": 0.82, "gaps": ["SRE exposure"] },
    "bullets_draft": ["…","…"]
  }
}
```

### 轮次 4｜导出

```
POST /threads/t_001/export
{ "format": "json" }
→ { "final_resume": { "work_experience": ["…","…"], "projects": [] } }
```

---

## 7. 子Agent 设计要点（无代码级别）

### 7.1 Bullet Polisher（无 JD）

* **输入**：一段经历/若干 bullets + `user_profile`
* **策略**：动词开头、数字量化、影响→方法（XYZ/STAR），长度控制（≤ 1–2 行）
* **输出**：`bullets_draft[]`（附评分/证据链/长度计数）
* **写回**：`bullets_draft`；`audit_log` 摘要

### 7.2 JD Parser

* **输入**：`raw_jd_list`（通常当前这一个）
* **策略**：抽 must/plus、职责、级别、关键词（同义词归一）
* **输出**：`jd_struct[]`
* **写回**：`jd_struct`

### 7.3 ATS Matcher

* **输入**：`resume_struct` + `jd_struct`
* **策略**：语义匹配、关键词覆盖、缺口定位与优先级
* **输出**：`match_report`（含建议补强点）
* **写回**：`match_report`

### 7.4 Critic/QA

* **输入**：`bullets_draft`（与 `user_profile` 约束）
* **策略**：重复检测、长度、语气一致性、敏感词；产出替代句
* **输出**：更新后的 `bullets_draft` + `qa_findings`

### 7.5 Exporter

* **输入**：`resume_struct` + `bullets_draft` + `user_profile`
* **输出**：`final_resume`（JSON；PDF 另行渲染）
* **写回**：`final_resume`

> **工具调用模式**：把每个 Worker 抽象成“带输入/输出 schema 的工具”。Router 生成 `tool_call` 指令，服务层严格校验输入/输出，失败写 `audit_log` 并回滚 checkpoint。

---

## 8. 提示词/路由策略（示例片段）

### 8.1 意图识别提示（摘要）

> *“你是路由器。根据消息内容与已知上下文，在下列意图中选择其一：`bullet_point_refine`、`ats_match`、`hitl`、`help`、`other`。输出 JSON：{intent, confidence, tool\_call?}。若无JD而用户要求对齐岗位，先引导上传JD。”*

### 8.2 Bullet Polisher 提示（摘要）

> *“改写为动词开头、1–2行、含具体指标；若无指标，基于上下文合理推断可量化表达但避免捏造；保持原事实；返回数组。”*

### 8.3 Critic/QA 提示（摘要）

> *“检查重复、长度、语气一致性，给出精简版；必要时用更有力的动词替换。”*

---

## 9. 测试与验收

### 9.1 单元测试

* **Router**：不同输入 → `intent` 判定；低置信度→澄清
* **Workers**：

  * Polisher：断言“动词开头/长度限制/至少含一个数字/不含空话”
  * JD Parser：正确抽取 must/plus/职责
  * ATS Matcher：覆盖率/缺口计算
* **幂等**：同 `idempotency_key` 重试不重复产生成本

### 9.2 集成测试（FastAPI TestClient）

* E2E：创建线程→润色→HITL→导出
* 动态切换：润色后→再贴 JD→ATS 分支→再次 HITL→导出
* 错误路径：外部模型超时/配额→返回可重试错误+回滚到上个 checkpoint

### 9.3 合同测试（Schema 断言）

* 所有 API 响应字段/类型/可空性；LLM 输出做**属性断言**（而非字面文本）

### 9.4 负载/稳定性

* 并发 100–300：对 `/chat` 压测；令牌预算/队列与退避
* 长对话：`messages` 总长> N 时进行**摘要回写**，对比摘要前后答案一致性

---

## 10. 运维与安全

* **日志与审计**：以 `thread_id` 为主键串联所有节点日志；`audit_log` 存放摘要（避免全量 PII）。
* **PII**：存储与导出前做 PII 扫描；为线程设置 **TTL**；提供 `DELETE /threads/{id}`。
* **版本化**：`prompt_pack`、`routing_policy`、`schema` 三线版本；每次变更可回放旧线程复现实验。
* **错误策略**：外部调用统一超时；**指数退避**；可配置**降级路径**（如 QA 失败不阻塞导出）。
* **成本控制**：

  * 最小上下文切片：只给模型看需要的字段
  * 消息摘要：阶段性把 `messages` 压缩到“决策纪要”
  * 关键路径缓存：对相同输入的解析与匹配结果做短期缓存

---

## 11. 常见设计取舍（FAQ）

* **一个 `/chat` 够吗？**
  够。把“语义意图+附件”都发到 `/chat`，让 Router 决定走哪条子流程；HITL 与导出仍建议单独路由，确保幂等与安全。
* **还需要 `/uploads` 吗？**
  若你有大文件（PDF）或异步 OCR 流程，保留 `/uploads` 会更清晰；否则 `/chat` 直接接纯文本最简单。
* **消息历史会爆吗？**
  会。请引入“**消息摘要** + **决策纪要** + **必要字段切片**”，并在每步后 checkpoint。
* **必须跑 Resume Parser 吗？**
  不必须。用户若直接提交 bullets，Polisher 直接工作；Parser 仅在需要结构化信息或下游 ATS 时启用。

---

## 12. 最终清单（落地就绪）

* [ ] 路由：`/threads`、`/threads/{id}/chat`、`/threads/{id}/confirm`、`/threads/{id}/export`、`/threads/{id}`（可选：`/audit`、`/delete`、`/uploads/*`）
* [ ] ThreadState & Schema：按 v1.1 定义
* [ ] Checkpointer：每节点保存；支持回滚
* [ ] Router：意图分类 + 工具调用契约
* [ ] Workers：Polisher（必选）、JD Parser/ATS（可选）、Critic/QA（推荐）、Exporter（必选）
* [ ] HITL：确认/编辑 → 幂等
* [ ] 测试：单测/集成/合同/负载
* [ ] 运维：日志、审计、PII、TTL、版本化、成本监控
