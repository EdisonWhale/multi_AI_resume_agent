# AI 简历优化多智能体代理（Multi-Agent）开发文档 · v1.2（含 LangGraph v0.6 实践）

> 本版对 v1.1 的增强：
>
> 1. 明确 **LangGraph v0.6** 推荐的多智能体“**监督者（Supervisor）+ 工作者（Workers）**”编排方式与 `Command` 路由；2) 解释 **线程/检查点** 的真实语义与何时落盘；3) 给出 **仅用 PostgreSQL** 跑通 demo 的最小数据库方案（Checkpointer + 可选 Store），以及何时需要 pgvector；4) 补充 **节点级缓存**、**短/长时记忆**、**HITL 中断点**、**thread\_id 传递** 等落地要点与风险位。

---

## 0) 快速确认：我们用的方法是不是 2025 年 LangGraph v0.6 的主流做法？

* **多智能体编排**：v0.6 官方文档明确推荐把各 Agent 作为图节点，由 **Supervisor（LLM）** 决定下一步调用哪个 Agent，并通过 `Command` 进行路由；该架构天然适合并行/Map-Reduce 的拓展。([LangChain AI][1])
* **持久化语义**：LangGraph 的持久化通过 **Checkpointer** 完成；**当你用 Checkpointer 编译图时**，在每个“**超步（super-step）**”结束会把 **共享状态（State）** 保存到 **线程（thread）**，从而支持 **HITL、记忆、回溯、容灾**。([LangChain AI][2])
* **数据库选型**：官方提供 **Postgres Checkpointer（PostgresSaver）** 与 **Postgres Store**（长时记忆的 KV/层级命名空间，**可选**语义检索）。这两者单用 Postgres 即可，无需外置向量库。([PyPI][3], [LangChain AI][4])
* **仅用 Postgres 能否跑 demo？** 能。只要用 **PostgresSaver** 做检查点，**不引入** Redis/向量库，也能完整跑通多轮对话、HITL 与恢复；若你要“长时记忆/检索”，再引入 **PostgresStore**，需要时才启用 pgvector。([LangChain AI][2])
* **版本脉络**：2025 年仍是 **0.6.x 主线**，如 0.6.5 引入了 **节点级缓存（含 Redis 集成）** 等优化，但这只是可选加速，与最小可运行架构无冲突。([GitHub][5], [LangChain Changelog][6], [LangChain Blog][7])

---

## 1) 目标与范围（与 v1.1 一致，略）

* 支持「通用 Bullet 润色」与「JD/ATS 定制优化」两条主线；多轮对话 + **HITL**；可随时在会话中切换意图。

---

## 2) 总体架构（结合 v0.6 推荐法）

```
[Client / CLI / Swagger UI]
        │  REST (JSON / (可选) SSE)
        ▼
[FastAPI 接口层 —— 单一对话入口 /threads/{id}/chat]
        │
        ▼
[服务层（Router/Supervisor）：意图识别 + 工具调用]
        │        ├─ Workers: BulletPolisher / JDParser / ATS / Critic / Exporter
        │        └─ 统一读写 ThreadState（必要字段最小化）
        ▼
[LangGraph v0.6：StateGraph + Command 路由 + Checkpointer + Store]
        │
        ▼
[PostgreSQL]
   ├─ Checkpointer（PostgresSaver）→ 多轮上下文/回溯/HITL
   └─ （可选）Store（PostgresStore）→ 长时记忆（KV/命名空间/可选 pgvector 语义检索）
```

* **Supervisor 路由**：使用官方推荐的 `Supervisor + Command` 模式在节点之间切换。([LangChain AI][1])
* **线程/检查点**：编译图时挂上 **PostgresSaver**，系统会在每个超步结束保存状态到 **thread**。([LangChain AI][2])
* **长时记忆**：当需要跨会话记忆/检索，再把 **PostgresStore** 注入编译（`compile(store=store)`），首次需 `store.setup()` 初始化表结构；支持层级命名空间与**可选**语义检索（pgvector）。([LangChain AI][8])
* **节点级缓存**（性能增强，可选）：v0.6.5 支持对节点级启用缓存，Redis 是常见后端之一；demo 阶段可不启用。([GitHub][5], [LangChain Changelog][6])
* **线程上下文（thread\_id）传递**：在节点函数中通过 `config` 拿到 `thread_id`；这是 v0.6 的标准通道。([LangChain AI][9])

---

## 3) ThreadState（统一契约，微调）

> **重要**：保持“**必要最小化共享**”，每个 Worker 只读写它需要的字段，减少 token 与耦合。

```json
{
  "thread_id": "t_123",
  "messages": [],
  "user_profile": { "style": "impact", "language": "zh", "quantify": true },
  "raw_resume": "…",
  "raw_jd_list": ["…", "…"],

  "resume_struct": {},
  "jd_struct": [],
  "match_report": {},

  "bullets_draft": [],
  "qa_findings": {},

  "final_resume": {},

  "status_flags": {
    "need_user_confirm": false,
    "ready_to_export": false,
    "last_intent": "bullet_point_refine|ats_match|help|other"
  },

  "audit_log": [],
  "versions": { "prompt_pack": "1.3.0", "routing_policy": "0.4.2", "schema": "v1.2" }
}
```

* **短时记忆**：`messages`/`state` 属于图内 **短时记忆**，跨多轮由 Checkpointer 维护；必要时做“摘要回写”。([LangChain AI][8])
* **长时记忆**（可选）：跨线程/跨会话的偏好、术语表等放 **Store**，按 `(namespace_tuple, key)` 组织；只有当“要跨线程共享/检索”时才写。([LangChain AI][4])

---

## 4) API 设计（保持“单一对话入口”）

* `POST /threads` —— 创建线程
* `POST /threads/{id}/chat` —— **唯一对话入口**（文本 + attachments；可选 SSE 流式）
* `POST /threads/{id}/confirm` —— HITL 确认/编辑（**请求体必填**）
* `POST /threads/{id}/export` —— 导出（json|pdf）
* `GET /threads/{id}` —— 查看当前状态（调试/面板）

> 说明：把“**语义输入 + 附件**”都收敛到 `/chat`，由 **Supervisor** 决定走通用润色还是 ATS 分支；HITL 与导出独立路由便于幂等。
> 如果后续引入服务器侧队列/多副本，可再评估 **LangGraph Server**（它在平台侧使用 **Postgres** 作数据库、**Redis** 作任务队列——我们本项目并**不要求**必须使用它）。([LangChain Docs][10])

---

## 5) 多轮对话与真实调用路径（范例回放）

### Round 0｜创建线程

* `POST /threads` → 返回 `thread_id`

### Round 1｜用户给出一段经历，要求“通用 bullet 润色”

* 输入：`/chat` 携带 `message` 与可选 `resume_text`
* **Supervisor**：判定 `intent=bullet_point_refine`（未检测到 JD）→ `BulletPolisher`
* **状态更新**：写入 `bullets_draft[]`，置 `need_user_confirm=true`
* 返回：初版 bullets + `next_action=confirm_required`

### Round 2｜HITL

* 输入：`/confirm`（勾选/编辑 + 偏好）
* **状态更新**：根据 `accept`/`edits` 更新 `bullets_draft`；更新 `user_profile`；如通过则置 `ready_to_export=true`

### Round 3｜用户贴 JD，要求 ATS 对齐

* **Supervisor**：`intent=ats_match` → `JDParser` → `ATSMatcher` →（必要时）`BulletPolisher` 二次改写 →（可选）`Critic/QA`
* **状态更新**：写回 `jd_struct[]`、`match_report`、新 `bullets_draft[]`；进入 HITL

### Round 4｜导出

* `/export` → `final_resume`（JSON；PDF 可由渲染器生成）

> **HITL 中断点**：可在图上对“human 节点/关键节点”设置 `interrupt_before`，让执行在该节点前自动暂停等待确认。([Medium][11])

---

## 6) 数据库方案（只用 PostgreSQL 的最小可用形态）

### 6.1 必备：检查点（Checkpointer）

* 组件：**PostgresSaver（langgraph-checkpoint-postgres）**
* 作用：把每个“超步”结束后的 **共享状态** 持久化到 **线程（thread）**；支持恢复/回滚/HITL。([LangChain AI][2], [PyPI][3])
* 关键点：

  * 编译图时挂载：**只有挂了 checkpointer，才会自动保存**。([LangChain AI][2])
  * 首次使用需做最小初始化（migrations）。([LangChain AI][8])

> ✅ **结论**：做 demo（多轮对话 + HITL + 恢复）——**只用 PostgresSaver 就够**，不需要 Redis、也不需要向量数据库。

### 6.2 可选：长时记忆 Store（KV / 命名空间 / 语义检索）

* 组件：**PostgresStore**（同步/异步版本都有）
* 用途：把**跨线程**或**跨会话**的知识/偏好放入 Store；当需要“按语义检索”时，才在同一个 Postgres 上启用 **pgvector**。([LangChain AI][4])
* 初始化：`store.setup()` 一次性建表；在编译时注入 `compile(store=store)`。([LangChain AI][8])
* 语义检索：v0.6 已在 **BaseStore** 层加入“语义搜索”，**PostgresStore/InMemoryStore 都支持**；生产时用 pgvector + 合适的索引策略。([LangChain Blog][12], [LangChain AI][4])

> ✅ **何时需要 pgvector？**
> 仅当你要**跨线程**做“按语义”查历史/知识库时；**不做语义检索**就**不必安装** pgvector，仍可用 KV/前缀搜索完成大多数配置/偏好场景。([LangChain AI][4])

### 6.3（可选）节点级缓存

* v0.6.5 起支持节点级缓存；Redis 是常见后端，能显著降低热路径成本与延迟；demo 阶段**可以跳过**。([GitHub][5], [LangChain Changelog][6])

---

## 7) 关键实现要点（与 v1.1 对齐 + v0.6 细化）

1. **意图识别（Router/Supervisor）**

   * 输出 `{ intent, confidence, tool_call }`；低置信度时**仍要给出最可能意图 + 明确引导**。
   * `Command` 路由到 Worker 节点，形成清晰的“节点图”。([LangChain AI][1])

2. **上下文与最小切片**

   * 节点函数签名 `(state, config, runtime)`；从 `config` 拿 `thread_id`，从 `runtime` 拿 `store/stream_writer`。([LangChain AI][9])
   * 只把必要字段喂给 LLM；其余字段在本地状态中传递。

3. **短/长时记忆分层**

   * 短时：`messages/State`（由 Checkpointer 持久化到 thread）。
   * 长时：**仅**需要跨线程共享/检索时写入 Store。([LangChain AI][8])

4. **HITL**

   * 通过 `interrupt_before=["human"]` 或在 Supervisor 决策后进入 `HITL` 状态；保存检查点后等待 `/confirm`。([Medium][11])

5. **幂等与回滚**

   * `/confirm` 必须携带 `accept/edits`；服务层维护 `idempotency_key` 去重；异常时回滚到上个 checkpoint。([LangChain AI][2])

6. **thread\_id 的位置**

   * 规范做法：`config["configurable"]["thread_id"] = <id>` 传入；社区也讨论了在 `context` 与 `configurable` 之间如何取舍，但 **thread\_id** 仍以 **config** 为准。([LangChain AI][9], [LangChain Forum][13])

---

## 8) 端到端示例（无代码级逻辑回放）

* **编译期**：`compile(checkpointer=PostgresSaver, store=（可选）PostgresStore)` → 确保首次 `setup()`。([LangChain AI][8])
* **运行期**：

  1. `/threads` 新建 → 生成 `thread_id`；
  2. `/chat`（带 message + attachments）→ **Supervisor** 判定意图 → `Command` 路由到 Worker；
  3. Worker 更新 `ThreadState` → **超步结束自动 checkpoint**；([LangChain AI][2])
  4. 若需 HITL → 在 human 节点前中断，等待 `/confirm`；([Medium][11])
  5. 反复对话/编辑，最后 `/export` 产出 `final_resume`。

---

## 9) 测试与验收（要点不变，补充校验项）

* **持久化正确性**：断言在关键节点后 **thread** 能看到最新状态（校验 Checkpointer 的超步落盘）。([LangChain AI][2])
* **长时记忆**（若启用 Store）：

  * `put/get/list` 正确；
  * 若开语义检索，确认 pgvector 索引可用 & 召回率/时延达标（HNSW/IVFFlat 取舍参照基准经验）。([LangChain][14], [Medium][15])
* **thread\_id 贯通**：单测 `config` 注入与节点侧读取得到同一值。([LangChain AI][9])
* **缓存禁用/启用 A/B**（若启用节点级缓存）：命中率、成本与延迟。([LangChain Changelog][6])

---

## 10) 运维与安全（补充）

* **只用 Postgres 的部署**：一个 Postgres 实例（可用 Docker/Cloud SQL/Aurora）即可覆盖 **Checkpointer** 与（可选）**Store**；无需 Redis 与外置向量库便能跑通 demo。([LangChain AI][8])
* **LangGraph Server（可选）**：若将来要用平台提供的服务端与队列，再关注它默认的 Postgres + Redis 组合；本项目当前阶段并非必需。([LangChain Docs][10])
* **可观测性**：建议接 Langfuse/自建 tracing，用 `thread_id` 串联全链路。([Langfuse][16])

---

## 11) FAQ（落地取舍）

* **Q：demo 一定要 pgvector 吗？**
  \*\*A：不需要。\*\*只做“通用润色 + ATS 优化 + HITL”，**PostgresSaver** 足够；长时记忆如果不做“语义检索”，`PostgresStore` 也可不启用索引。([LangChain AI][2])
* **Q：为什么坚持“单一对话入口”？**
  让 **Supervisor** 在服务层做“意图路由”，配合检查点把状态对齐，避免多入口带来的状态漂移与幂等复杂度。
* **Q：v0.6 里缓存/并行要不要上？**
  不是必须。等功能稳定、调用量上来再评估；上了也不影响架构。([GitHub][5])

---

## 12) 最终落地清单（按优先级）

**Phase 0（最小可用）**

* [ ] `POST /threads`、`/threads/{id}/chat`、`/threads/{id}`、`/threads/{id}/confirm`、`/threads/{id}/export`
* [ ] **Supervisor + Workers**（BulletPolisher 必选；JDParser/ATS 可后加；Critic 推荐）
* [ ] **PostgresSaver**：编译时挂上；**每超步 checkpoint**；恢复/回滚验证通过。([LangChain AI][2])

**Phase 1（体验增强）**

* [ ] 短时记忆的“摘要回写”
* [ ] HITL 的 `interrupt_before` 与 UI 提示流([Medium][11])

**Phase 2（可选的长时记忆）**

* [ ] 注入 **PostgresStore** + `store.setup()`；
* [ ] 若要语义检索，再开启 pgvector 与合适索引。([LangChain AI][8])

**Phase 3（性能与运维）**

* [ ] 节点级缓存（视业务热度决定）([LangChain Changelog][6])
* [ ] 观测/审计/成本面板（Langfuse 等）([Langfuse][16])

---

### 参考要点（核心结论的出处）

* 多智能体 Supervisor + Command 路由（v0.6 概念/教程）。([LangChain AI][1])
* 持久化语义（线程/超步/检查点）。([LangChain AI][2])
* Postgres Checkpointer（PostgresSaver）说明。([PyPI][3])
* Store（长时记忆，KV/命名空间/可选语义检索）与生产用法（`compile(store=...)`，`store.setup()`）。([LangChain AI][4])
* 语义检索在 Store 的支持（含 pgvector）。([LangChain Blog][12])
* 节点级缓存（v0.6.5）。([GitHub][5], [LangChain Changelog][6])
* 节点函数拿 `thread_id` 的方式（`config`）。([LangChain AI][9])
* HITL 中断点（`interrupt_before` 示例）。([Medium][11])
* LangGraph Server 的 Postgres/Redis 组件（仅在用服务端框架时相关）。([LangChain Docs][10])
