"""coding_agent 包：企业级 Coding Agent 的顶层命名空间。

模块分层：
    config         —— 分层配置
    model          —— 模型工厂
    agent          —— Agent 编排（LangGraph）
    chat           —— 流式对话接口
    tools          —— 工具集
    cli            —— 终端界面
    sandbox        —— 执行沙箱（P2）
    security       —— 安全/审计（P3）
    storage        —— 持久化（P3）
    observability  —— 观测（P4）
    mcp            —— MCP 客户端（P5）
"""

# __version__：包版本号（与 pyproject.toml 保持一致）
__version__ = "0.1.0"
