"""Agent 包：Agent 的创建与编排。

P0 阶段：暴露 create_react_agent（无状态 ReAct Agent）。
P1 阶段：新增 LangGraph 状态机（graph.py / state.py / nodes.py）。
"""

# 导出 ReAct Agent 构造工厂
from coding_agent.agents.react_agent import create_react_agent

# __all__：显式声明公开符号
__all__ = ["create_react_agent"]
