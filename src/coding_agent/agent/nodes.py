"""Agent 节点实现：状态机中各个处理节点的逻辑。"""

# AgentState：状态结构类型（类型标注用）
from coding_agent.agent.state import AgentState


def make_agent_node(llm):
    """生成"模型节点"函数（闭包捕获绑定好工具的模型）。

    参数：
        llm : 已 bind_tools 的模型对象（能产出 tool_calls）

    返回：
        callable —— 符合 LangGraph 节点签名的函数 (state) -> partial_state。
    """

    def agent_node(state: AgentState) -> dict:
        """模型节点：把当前全部消息交给模型，返回模型的新消息。

        参数：
            state : AgentState —— 当前状态（含消息历史与工具结果）

        返回：
            dict —— 状态增量（仅 messages 字段，含模型响应，可能带 tool_calls）
        """
        # response：模型对当前消息历史的响应（AI 消息；若决定调用工具则含 tool_calls）
        response = llm.invoke(state["messages"])
        # 返回状态增量：追加模型响应消息（add_messages 会将其并入 messages）
        return {"messages": [response]}

    # 返回闭包节点函数
    return agent_node
