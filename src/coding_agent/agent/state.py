"""Agent 状态定义：LangGraph 状态机在各节点间传递的数据结构。"""

# Annotated：为字段附加"归并方式"注解（如消息列表用 add_messages 累加）
from typing import Annotated, TypedDict

# BaseMessage：LangChain 消息基类（人类/AI/工具消息的统一类型）
from langchain_core.messages import BaseMessage

# add_messages：LangGraph 提供的消息归并器（新消息追加，而非整体覆盖）
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """状态机的完整状态结构。

    字段说明：
        messages  : 对话消息历史（含用户/AI/工具消息），用 add_messages 累加
        mode      : 交互模式（chat / plan / execute，P1 先保留字段，后续启用）
        workspace : 工作区根目录路径（字符串形式，便于序列化）
        usage     : token/成本累计信息（P4 记账用，P1 先占位为空字典）
        session_id: 会话唯一标识（P1 会话持久化时使用）
    """

    # messages：消息列表，Annotated[..., add_messages] 表示增量追加而非替换
    messages: Annotated[list[BaseMessage], add_messages]
    # mode：交互模式字符串，默认 "chat"
    mode: str
    # workspace：工作区根目录字符串
    workspace: str
    # usage：用量累计字典（token/成本），默认空字典
    usage: dict
    # session_id：会话标识，默认空字符串
    session_id: str
