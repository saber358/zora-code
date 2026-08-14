"""Agent 包：Agent 的创建与编排（LangGraph 状态机）。

对外暴露：
    build_agent : 构建并编译 LangGraph 状态机
    agent       : 模块级单例状态机（复用）
    AgentState  : 状态结构定义

历史：react_agent.py 为 P0 保留的旧入口（create_agent），现已由 LangGraph 取代。
"""

# 导出 LangGraph 状态机的构建函数与单例
from coding_agent.agent.graph import agent, build_agent
# 导出状态结构类型
from coding_agent.agent.state import AgentState

# __all__：显式声明公开符号
__all__ = ["build_agent", "agent", "AgentState"]
