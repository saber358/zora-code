# Loom Code（织码）

企业级 Coding Agent：基于 LangChain/LangGraph 的 CLI 编码助手。

> 名字由来：Loom（织机）——LangChain 的「链」是织出来的，Loom Code 即「织码」。

> 实施方案见 [docs/implementation-plan.md](docs/implementation-plan.md)。

## 快速开始

```bash
# 1. 安装依赖（建议使用虚拟环境）
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e .

# 2. 配置环境变量
cp .env.example .env            # 填入真实的 OPENAI_BASE_URL / OPENAI_API_KEY / OPENAI_MODEL

# 3. 启动交互式 CLI
coding-agent
# 或
python -m coding_agent
```

## 项目结构

```
src/coding_agent/
├── main.py              # 入口
├── config/              # 分层配置（pydantic-settings）
├── model/               # 模型工厂
├── agent/               # LangGraph 状态机（计划-执行-HITL）
├── tools/               # 工具（filesystem/search/shell/git/...）
├── sandbox/             # 命令执行沙箱
├── security/            # 权限/审计/密钥
├── storage/             # 会话/审计/成本持久化
├── observability/       # tracing/metrics/cost
├── cli/                 # 交互 TUI、slash 命令、渲染
└── mcp/                 # MCP 客户端
```

## 里程碑

- **P0 工程地基**：打包、配置、src 布局、CI（进行中）
- **P1 核心 Agent**：LangGraph + 工具 + CLI 模式
- **P2 安全沙箱**：沙箱、白名单、HITL 审批
- **P3 企业化**：配置分层、审计、RBAC
- **P4 观测+成本**：tracing、metrics、成本控制
- **P5 进阶**：MCP、多 agent、评测基准
