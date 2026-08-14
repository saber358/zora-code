"""LangGraph 状态机构建：Agent(模型) ⇄ 工具 的执行循环。

图结构：
    START ──► agent ──(有 tool_calls?)──► tools ──► agent ──► ... ──► END
                │                            ▲
                └────────(无 tool_calls)──────┘ 直接走向 END

即：模型产出工具调用 → 执行工具 → 结果喂回模型 → 直到模型不再调用工具。
"""

# StateGraph：状态机构建器；START/END：图的起点/终点常量
from langgraph.graph import StateGraph, START, END
# ToolNode：工具执行节点；tools_condition：判断是否继续调用工具的路由函数
from langgraph.prebuilt import ToolNode, tools_condition
from openai.types.beta.threads.runs.code_interpreter_output_image import Image

# AgentState：状态结构定义
from coding_agent.agent.state import AgentState
# make_agent_node：模型节点工厂
from coding_agent.agent.nodes import make_agent_node
# model：全局模型单例
from coding_agent.model.base_model import model
# build_default_tools：默认工具列表
from coding_agent.tools.registry import build_default_tools


def build_agent():
    """构建并编译 Agent 状态机。

    返回：
        CompiledGraph —— 可调用 .stream(...) / .invoke(...) 的编译后状态机。
    """
    # tools：P1 默认工具对象列表（供模型绑定与 ToolNode 执行）
    tools = build_default_tools()
    # llm_with_tools：绑定工具后的模型（使模型输出可含 tool_calls）
    llm_with_tools = model.bind_tools(tools)

    # builder：以 AgentState 为状态结构创建状态机构建器
    builder = StateGraph(AgentState)

    # 添加两个节点：
    #   "agent" —— 模型节点（决策下一步）
    #   "tools" —— 工具执行节点（真正运行被调用的工具）
    builder.add_node("agent", make_agent_node(llm_with_tools))
    builder.add_node("tools", ToolNode(tools))

    # 图的入口：START → agent
    builder.add_edge(START, "agent")

    # agent 之后的条件路由：用 tools_condition 判断
    #   返回 "tools" → 走向 tools 节点；返回 END → 结束
    #   path_map 把返回值映射到目标节点名（END 常量即 "__end__"）
    builder.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})

    # tools → agent：工具结果喂回模型，形成"推理-行动"循环
    builder.add_edge("tools", "agent")

    # 编译并返回可运行的状态机
    return builder.compile()


# agent：模块级单例状态机（import 本模块时编译一次，后续复用，避免重复编译开销）
agent = build_agent()


