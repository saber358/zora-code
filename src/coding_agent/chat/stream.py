"""对话入口模块：把用户输入交给 LangGraph Agent，产出流式结果。

提供两种接口：
    chat_with_ai  —— 同步迭代器，产出 (chunk, metadata) 元组（底层 messages 流，兼容旧用法）
    stream_events —— 异步迭代器，产出结构化事件（TextEvent/ToolStartEvent/ToolEndEvent），
                     供 CLI 渲染 Claude Code 风格的工具状态 UI
"""

# agent：模块级 LangGraph 状态机单例
from coding_agent.agent.graph import agent
# settings：全局配置单例（提供工作区根目录）
from coding_agent.config.settings import settings
# 事件数据类
from coding_agent.chat.events import TextEvent, ToolPendingEvent, ToolStartEvent, ToolEndEvent

# _CONFIG：运行时配置字典（传入 recursion_limit，防止复杂任务触发 25 步默认递归上限）
_CONFIG = {"recursion_limit": settings.recursion_limit}


def _initial_state(user_input: str) -> dict:
    """构造状态机的初始状态字典。

    参数：
        user_input : str —— 用户输入的自然语言消息

    返回：
        dict —— 完整初始状态（消息、模式、工作区、用量、会话标识）。
    """
    # 返回完整初始状态（所有字段一次性填充）
    return {
        "messages": [{"role": "user", "content": user_input}],  # 用户消息（角色 user）
        "mode": "chat",                     # 交互模式：chat（当前固定）
        "workspace": str(settings.workspace_root),  # 工作区根目录字符串
        "usage": {},                        # 用量累计：空字典
        "session_id": "",                   # 会话标识：当前暂为空
    }


def chat_with_ai(user_input):
    """以同步流式方式对话（底层 stream_mode="messages"，兼容旧用法）。

    参数：
        user_input : str —— 用户输入

    返回：
        iterator —— 每项为 (message_chunk, metadata) 元组。
    """
    # 以消息级流式模式运行状态机
    return agent.stream(
        _initial_state(user_input),   # 初始状态
        stream_mode="messages",       # 消息级流式
        config=_CONFIG,               # 运行时配置（递归上限）
    )


async def stream_events(user_input: str):
    """异步产出结构化事件流，供 CLI 渲染工具状态 UI。

    参数：
        user_input : str —— 用户输入

    产出（async generator）：
        TextEvent       —— AI 文本片段
        ToolStartEvent  —— 工具调用开始
        ToolEndEvent    —— 工具调用结束
    """
    # pending_announced：已产出 ToolPendingEvent 的工具名集合（避免流式分片重复产出）
    pending_announced = set()
    # 遍历底层 astream_events 事件流（v2 协议，事件更稳定）
    async for event in agent.astream_events(_initial_state(user_input), version="v2", config=_CONFIG):
        # kind：事件类型字符串
        kind = event.get("event")
        # data：事件负载字典（chunk / input / output 等）
        data = event.get("data", {})

        # ---- 模型流式文本片段 / 工具调用预告 ----
        if kind == "on_chat_model_stream":
            # chunk：模型产出的消息块（AIMessageChunk）
            chunk = data.get("chunk")
            # tc_list：模型即将调用的工具（流式分片，name 仅首个 chunk 非空）
            tc_list = getattr(chunk, "tool_calls", None)
            # 检测到工具调用预告时，产出 ToolPendingEvent（仅首次，避免重复）
            if tc_list:
                for tc in tc_list:
                    # tc_name：工具名（后续分片为空字符串，跳过）
                    tc_name = tc.get("name") if isinstance(tc, dict) else None
                    if tc_name and tc_name not in pending_announced:
                        pending_announced.add(tc_name)
                        yield ToolPendingEvent(name=tc_name)
            # content：文本内容（工具调用阶段可能为空，空则跳过）
            content = getattr(chunk, "content", "")
            # 仅在有文本时产出事件
            if content:
                yield TextEvent(content=content)

        # ---- 工具调用开始 ----
        elif kind == "on_tool_start":
            # 产出工具开始事件：工具名 + 完整参数字典
            yield ToolStartEvent(
                name=event.get("name", ""),      # 工具名
                args=data.get("input", {}) or {},  # 参数（缺省给空字典）
            )

        # ---- 工具调用结束 ----
        elif kind == "on_tool_end":
            # output：工具返回对象（通常为 ToolMessage，含 content 字符串）
            output = data.get("output")
            # 提取文本结果：优先取 .content，否则退化为字符串表示
            content = getattr(output, "content", str(output) if output is not None else "")
            # 产出工具结束事件
            yield ToolEndEvent(
                name=event.get("name", ""),  # 工具名
                output=content,              # 完整文本结果
            )
