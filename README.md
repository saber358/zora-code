# Zora Code（曙光代码）

企业级 Coding Agent：基于 LangChain/LangGraph 的 CLI 编码助手。

> **名字寓意**：Zora 意为「黎明、曙光、破晓晨光」——
> 黑暗总会过去，黎明即将到来。

> 实施方案见 [docs/implementation-plan.md](docs/implementation-plan.md)。

## 快速开始

```bash
# 1. 安装依赖（建议使用虚拟环境）
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e .

# 2. 配置模型接入（二选一，环境变量优先级更高）
#    方式 A（推荐）：编辑用户配置文件（首次运行自动生成）
#      Windows: C:\Users\<你>\.zora\config.toml，填入 [model] 下的 base_url / api_key / model
#    方式 B：环境变量
#      $env:ZORA_BASE_URL="..."; $env:ZORA_API_KEY="..."; $env:ZORA_MODEL="..."

# 3. 启动交互式 CLI
coding-agent
# 或
python -m coding_agent
```

## 项目结构

```
src/coding_agent/
├── main.py              # 入口
├── config/              # 配置：ZORA_* 环境变量 → ~/.zora/config.toml → 默认值
├── model/               # 模型工厂（factory.py，OpenAI 兼容协议）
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
