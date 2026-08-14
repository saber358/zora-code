# 企业级 Coding Agent 实施方案

> 目标：基于现有 `langchain` + `cli` 原型，演进为一个可落地、可审计、可观测、可安全执行代码的企业级 Coding Agent。
> 版本：v1.0　|　状态：待评审

---

## 0. 现状盘点与目标

### 0.1 现状（已确认）

| 维度 | 现状 | 差距 |
|------|------|------|
| Agent | `create_agent(model)` 无工具、无状态、无 checkpoint | 无文件/搜索/执行能力，无持久化 |
| 模型 | `init_chat_model('openai', 'gpt-5.5')` + 自定义 base_url（OpenAI 兼容第三方 API） | ✅ 已确认，无需改动 |
| 工具 | `weather.py` 未接入 agent | 仅演示 |
| CLI | prompt_toolkit 交互循环 + spinner + 横幅 | 无会话管理、无 slash 命令、无 diff 渲染 |
| 配置 | `.env` 明文存 key | 无分层配置、无密钥管理 |
| 安全 | 无沙箱、无权限、无审批 | 直接执行将带来注入/越权风险 |
| 观测 | 无 | 无 tracing/metrics/成本 |
| 工程 | 无 pyproject、无 git、无 CI、无测试 | 不可复现、不可交付 |

### 0.2 目标定义

1. **Agent 能力**：能读/写/改代码、检索代码库、执行受限命令、操作 git，并流式输出。
2. **企业级要求**：认证与 RBAC、审计日志、沙箱隔离、密钥安全、配置分层、观测与成本控制。
3. **工程化要求**：可安装、可测试、可 CI、有评测基准。
4. **体验要求**：接近 Codex/Claude Code 的 CLI 交互（模式、slash 命令、diff 高亮、会话恢复）。

### 0.3 关键假设与决策点（需评审确认，见第 9 节）

| # | 决策点 | 本方案的默认假设 |
|---|--------|------------------|
| D1 | 模型供应商 | ✅ 已确认：第三方 OpenAI 兼容 API，保持现状 |
| D2 | 部署形态 | CLI-first（开发者本机/容器），企业控制面作为可选后端，不强行 client/server |
| D3 | 执行沙箱 | 本地子进程 + 资源限制（默认），Docker/gVisor 作为增强项 |
| D4 | 观测后端 | Langfuse（开源自托管优先）或 LangSmith（二选一） |
| D5 | 持久化 | SQLite（默认单机）→ PostgreSQL（多用户/集中式） |

---

## 1. 总体架构

### 1.1 分层架构

```
┌─────────────────────────────────────────────────────────┐
│  CLI 层（presentation）                                  │
│  TUI (prompt_toolkit + rich) · slash 命令 · 渲染 · 模式 │
└──────────────────────────┬──────────────────────────────┘
                           │ 流式协议 (chunk, metadata)
┌──────────────────────────▼──────────────────────────────┐
│  Agent 编排层（LangGraph）                               │
│  状态机 · 计划-执行 · HITL 审批 · checkpoint/恢复        │
└──────────────────────────┬──────────────────────────────┘
                           │ 工具调用
┌──────────────────────────▼──────────────────────────────┐
│  工具层（tools）                                         │
│  filesystem · search · shell · git · web · memory · MCP │
└──────────────┬──────────────────────────┬───────────────┘
               │                          │
┌──────────────▼─────────────┐  ┌─────────▼──────────────┐
│  安全层（security）         │  │ 模型层（model）         │
│  沙箱 · 权限 · 审计 · 密钥 │  │ 抽象 · 路由 · fallback  │
└──────────────┬─────────────┘  └─────────┬──────────────┘
               │                          │
┌──────────────▼──────────────────────────▼──────────────┐
│  基础层（infra）                                         │
│  配置 (pydantic-settings) · 存储 (SQLAlchemy) · 观测    │
│  日志 (structlog) · 观测 (Langfuse/LangSmith)           │
└─────────────────────────────────────────────────────────┘
```

### 1.2 技术选型

| 关注点 | 选型 | 理由 |
|--------|------|------|
| 编排 | **langgraph**（替代 `create_agent`） | 有状态、可 checkpoint、可中断、可 HITL |
| 模型接入 | langchain-openai / langchain-anthropic | 与现有代码一致 |
| 配置 | pydantic-settings | 类型安全、分层、环境变量 |
| TUI | prompt_toolkit + rich | 保留现有 spinner，新增 diff/markdown 渲染 |
| 子命令 | typer（或 click） | 结构化 CLI |
| 持久化 | SQLAlchemy 2.0 + SQLite/PostgreSQL | 会话/审计/成本统一 ORM |
| 日志 | structlog | 结构化、JSON、可检索 |
| 观测 | Langfuse 或 LangSmith | 追踪、token/成本统计 |
| git | GitPython（或直接 subprocess） | 分支/提交/暂存 |
| 代码检索 | ripgrep（grep/glob）+ tree-sitter（AST 可选） | 快速、精确 |
| 沙箱 | subprocess + rlimit + 命令白名单；Docker 增强 | 渐进式，先轻后重 |

---

## 2. 目标目录结构

```
langchain/
├── pyproject.toml               # 打包、依赖、入口点
├── README.md
├── .env.example                 # 模板（不含真实 key）
├── .gitignore
├── docs/
│   └── implementation-plan.md   # 本文档
├── src/coding_agent/            # 包名（由 agent_core 演进而来）
│   ├── __init__.py
│   ├── main.py                  # 入口：python -m coding_agent
│   ├── config/
│   │   ├── settings.py          # pydantic-settings：分层配置
│   │   └── providers.yaml       # 供应商/模型路由表
│   ├── model/
│   │   ├── factory.py           # 多供应商统一构造
│   │   └── router.py            # 路由/fallback/重试
│   ├── agent/
│   │   ├── graph.py             # LangGraph 状态机（计划-执行-HITL）
│   │   ├── state.py             # AgentState 定义
│   │   ├── nodes.py             # 各节点实现
│   │   └── prompts/             # 系统提示词（可版本化）
│   ├── tools/
│   │   ├── registry.py          # 工具注册与权限元数据
│   │   ├── filesystem/          # read/write/edit/list（含 diff）
│   │   ├── search/              # grep/glob/符号检索
│   │   ├── shell/               # 受限命令执行（走沙箱）
│   │   ├── git/                 # status/diff/add/commit/branch
│   │   ├── web/                 # web 搜索/文档
│   │   └── memory/              # 会话记忆/scratchpad
│   ├── sandbox/
│   │   ├── executor.py          # 执行器抽象
│   │   ├── local.py             # 本地子进程 + 资源限制
│   │   └── docker.py            # Docker/gVisor 隔离（增强）
│   ├── security/
│   │   ├── permissions.py       # 权限判定/审批策略
│   │   ├── audit.py             # 不可变审计日志
│   │   ├── secrets.py           # 密钥管理/PII 脱敏
│   │   └── rbac.py              # 角色与访问控制
│   ├── storage/
│   │   ├── models.py            # ORM：session/audit/cost
│   │   └── repo.py              # 数据访问层
│   ├── observability/
│   │   ├── tracing.py           # Langfuse/LangSmith 集成
│   │   └── cost.py              # token/成本记账与预算
│   ├── cli/
│   │   ├── app.py               # 交互循环 + 模式
│   │   ├── commands.py          # slash 命令
│   │   ├── render.py            # diff/语法高亮/markdown
│   │   ├── spinner.py           # 复用现有动画
│   │   └── banner.py            # 复用现有横幅
│   └── mcp/
│       └── client.py            # MCP 客户端（消费外部工具）
├── tests/
│   ├── unit/                    # 各模块单测
│   ├── integration/             # agent 集成测试
│   └── eval/                    # 任务评测基准
└── scripts/
    └── eval_runner.py           # 评测执行器
```

> 说明：可将现有 `agent_core` 重命名为 `coding_agent`（更贴业务），也可保留原包名、仅内部重组——二选一，见 D6。

---

## 3. 核心 Agent 设计（LangGraph）

### 3.1 状态机（计划-执行-HITL）

```
                    ┌──────────────┐
   用户输入 ───────► │  planner     │ 产出任务计划（可选）
                    └──────┬───────┘
                           ▼
                    ┌──────────────┐
              ┌────►│  executor    │ 调用工具（循环）
              │     └──────┬───────┘
              │            │ 工具调用需审批?
              │      ┌─────▼──────┐   是    ┌─────────────┐
              │      │ 权限判定    │────────►│  human_approval │──(拒绝)→ 记录并回退
              │      └─────┬──────┘   否    └──────┬──────┘
              │            │ 执行                  │ 通过
              │      ┌─────▼──────┐               │
              └──────│ 观察结果    │◄──────────────┘
                     └─────┬──────┘
                           │ 完成/达到上限
                           ▼
                    ┌──────────────┐
                    │  finalize     │ 产出最终回答/变更摘要
                    └──────────────┘
```

### 3.2 AgentState 关键字段

```python
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    plan: list[PlanStep]            # 计划步骤
    mode: str                       # chat | plan | execute
    workspace: str                  # 沙箱根目录
    pending_approval: dict | None   # 待审批工具调用
    usage: dict                     # token/成本累计
    session_id: str                 # 持久化/恢复标识
```

### 3.3 流式协议（向后兼容现有 CLI）

沿用现有 `stream_mode="messages"` 的 `(chunk, metadata)` 协议，并扩展 metadata：
- `metadata["tool_start"]` / `metadata["tool_end"]`：工具执行起止（用于进度显示）
- `metadata["approval"]`：需要人工审批时中断
- `metadata["diff"]`：文件变更 diff，供 CLI 高亮渲染

### 3.4 工具清单（分阶段）

| 阶段 | 工具 | 说明 |
|------|------|------|
| P1 | `read_file` / `write_file` / `edit_file` / `list_dir` | 文件读写，edit 基于精确替换并返回 diff |
| P1 | `grep` / `glob` / `symbol_search` | ripgrep 检索 + AST 符号（tree-sitter） |
| P1 | `run_shell` | 受限命令（走沙箱） |
| P1 | `git_status` / `git_diff` / `git_commit` / `git_branch` | git 操作 |
| P2 | `web_search` / `fetch_docs` | 检索外部知识 |
| P3 | `mcp_invoke` | 调用外部 MCP 工具 |
| P3 | `run_tests` / `manage_deps` | 测试运行、依赖管理 |

每个工具注册时声明元数据：`name`、`description`、`risk_level`（low/medium/high）、`requires_approval`、`schema`（结构化参数）。

---

## 4. 企业级能力

### 4.1 安全与沙箱

- **执行沙箱**：默认本地子进程，施加 CPU/内存/超时/最大输出限制；命令走**白名单**（如 `ls`、`git`、`python`、`pytest` 等），危险命令（`rm -rf`、`curl | sh`、`sudo`）默认拒绝或需审批。
- **路径隔离**：所有文件/命令操作限制在 `workspace` 根目录内，越界路径（`../`、绝对路径、符号链接逃逸）拒绝。
- **增强隔离**：敏感项目启用 Docker/gVisor，挂载只读根 + 可写 workspace。
- **提示注入防护**：对模型输出中的命令/路径做二次校验；危险操作强制 HITL。

### 4.2 认证与 RBAC

- 单机：基于 OS 用户 + 本地会话。
- 集中式（可选后端）：SSO/OIDC；角色 `admin` / `developer` / `viewer`。
- 权限模型：`角色 → 工具白名单 → 路径范围`，`viewer` 只读，`developer` 可写受限目录，`admin` 可改配置。

### 4.3 审计日志（不可变）

- 记录每次：模型请求/响应（内容哈希）、工具调用（工具名、参数、结果摘要）、审批事件（谁/何时/通过否）、用户身份、会话、时间戳。
- 采用 append-only（写入后不可改），可落 SQLite/PostgreSQL 或追加日志文件。
- 敏感字段（密钥、token）自动脱敏。

### 4.4 密钥与配置管理

- 用 pydantic-settings 做**分层配置**：`系统默认 → 组织 → 项目 → 用户 → 环境变量`（后者覆盖前者）。
- 密钥来源：环境变量 / OS keyring / 密钥管理器（Vault/AWS SM）；**不落库、不入日志**。
- `.env` 仅作为本地开发模板（`.env.example` 提交，真实 `.env` 进 .gitignore）。

### 4.5 观测性

- **Tracing**：Langfuse/LangSmith 记录每轮 agent 的 token、延迟、工具调用链。
- **Metrics**：请求数、成功率、平均延迟、token 消耗、审批率。
- **成本**：按模型单价实时记账，支持预算/配额告警与熔断。

### 4.6 成本控制

- 模型路由与 fallback（高价值任务用强模型，简单任务降级）。
- 上下文压缩/裁剪，避免超长历史爆 token。
- 预算上限：超限熔断并提示。

---

## 5. CLI 体验

### 5.1 交互模式

| 模式 | 说明 |
|------|------|
| `chat` | 纯对话（默认，接近现状） |
| `plan` | 只出计划，不执行（先计划后执行） |
| `execute` | 计划通过后自动执行（可配审批策略） |
| `headless` | 非交互（CI/脚本，`--non-interactive --json`） |

### 5.2 Slash 命令

`/model`、`/mode`、`/workspace`、`/tools`、`/history`、`/session save|resume|list`、`/approve`、`/diff`、`/budget`、`/help`。

### 5.3 输出渲染

- 文件变更用**diff 视图**（增删高亮）。
- 代码块语法高亮；markdown 渲染。
- 工具执行进度条（复用/扩展 spinner）。
- 审批提示清晰展示「要执行什么 + 风险等级 + 影响范围」。

---

## 6. 分阶段实施路线图

> 预估人力按 1–2 名开发者估算；阶段间可并行（如 P1 与 P2 部分并行）。

### Phase 0 —— 工程地基（约 1 周）

- [x] 模型接入已确认（D1：第三方 OpenAI 兼容 API，保持现状，无需改动）。
- [ ] 新增 `pyproject.toml`（依赖、`coding_agent` 入口点）。
- [ ] `git init` + `.gitignore` + `.env.example`。
- [ ] 引入 pydantic-settings、structlog、typer。
- [ ] 建立 `src/` 布局，迁移现有代码。
- [ ] 配置 CI（ruff + mypy + pytest）。

### Phase 1 —— 核心 Agent + 工具（约 2–3 周）

- [ ] LangGraph 状态机（planner/executor/finalize）。
- [ ] 工具注册表 + 元数据（risk/approval/schema）。
- [ ] filesystem / search / shell / git 四类工具。
- [ ] 流式协议扩展（tool_start/end、diff metadata）。
- [ ] CLI：模式切换 + 首批 slash 命令 + diff 渲染。
- [ ] 会话持久化与恢复（checkpoint）。

### Phase 2 —— 安全沙箱 + 权限（约 1–2 周）

- [ ] 本地执行沙箱（rlimit/超时/白名单）。
- [ ] 路径隔离与越界防护。
- [ ] HITL 审批（按风险级别触发）。
- [ ] 提示注入防护（命令/路径二次校验）。
- [ ] 单测覆盖沙箱与权限边界。

### Phase 3 —— 企业化（约 2–3 周）

- [ ] 分层配置（系统/组织/项目/用户）。
- [ ] 密钥管理 + PII 脱敏。
- [ ] 不可变审计日志 + 存储模型。
- [ ] RBAC（单机先行，集中式后端可选）。
- [ ] 多 workspace 支持。

### Phase 4 —— 观测 + 成本（约 1–2 周）

- [ ] Langfuse/LangSmith tracing 集成。
- [ ] metrics 采集与告警。
- [ ] token/成本记账 + 预算熔断。
- [ ] 模型路由与 fallback。

### Phase 5 —— 进阶（持续）

- [ ] MCP 客户端（消费外部工具生态）。
- [ ] 计划-执行多 agent / 子任务委派。
- [ ] 评测基准（见第 7 节）接入 CI。
- [ ] 插件机制与提示词版本化。

---

## 7. 测试与评测

### 7.1 单元/集成测试

- 每个工具单测（文件、检索、git mock）。
- 沙箱越界/危险命令的**负向测试**。
- 权限与审批策略测试。
- LangGraph 状态机测试（mock 模型）。

### 7.2 Agent 评测基准

- **任务式评测**：准备一批真实编码任务（修 bug、写函数、重构），评估「通过率、一次成功率、diff 正确性」。
- **回归评测**：golden 用例防止能力回退。
- **安全评测**：注入攻击样本、越权尝试，验证防护。
- 参考 SWE-bench-lite 构建内部小型基准，接入 CI 定期跑。

---

## 8. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| 模型执行任意命令（注入） | 高 | 沙箱 + 白名单 + HITL + 二次校验 |
| 密钥/敏感信息泄露 | 高 | 密钥不落库、日志脱敏、路径隔离 |
| token/成本失控 | 中 | 预算熔断、上下文压缩、模型路由 |
| 模型输出不稳定 | 中 | 评测基准 + 版本化提示词 + fallback |
| 长上下文爆窗口 | 中 | 摘要压缩、工具结果裁剪 |
| 依赖/环境漂移 | 低 | pyproject 锁版本 + CI |

---

## 9. 需要你确认的关键决策

| # | 决策 | 选项 | 我的建议 |
|---|------|------|----------|
| D1 | 模型供应商 | ✅ 已确认：OpenAI 兼容第三方 API | 保持现状（`openai` + `gpt-5.5` + 自定义 base_url），无需改动 |
| D2 | 部署形态 | A. CLI-first B. client/server 集中式 | 先 A，预留 B 的存储/审计抽象 |
| D3 | 沙箱 | A. 本地子进程 B. Docker/gVisor | 先 A，敏感场景加 B |
| D4 | 观测 | A. Langfuse B. LangSmith | A（可自托管） |
| D5 | 持久化 | A. SQLite B. PostgreSQL | 先 A，集中式切 B |
| D6 | 包名 | A. 保留 `agent_core` B. 更名 `coding_agent` | B 更贴业务，迁移成本低 |

---

## 附：Phase 0 立即可做的最小修复（无需等评审）

1. ~~修正 `.env` 的 provider/key/model 匹配~~ —— D1 已确认无需改动（第三方 OpenAI 兼容 API）。
2. 新增 `pyproject.toml` 并声明依赖。
3. `git init` + 提交当前基线。
4. 把 `weather.py` 接入 agent 或删除，避免误导。
