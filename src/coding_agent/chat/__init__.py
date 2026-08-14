"""对话包：对外提供稳定的流式对话接口。

对外暴露：
    chat_with_ai : 同步迭代器（底层 messages 流，兼容旧用法）
    stream_events: 异步结构化事件流（CLI 渲染用）
"""

# 导出对话接口
from coding_agent.chat.stream import chat_with_ai, stream_events

# __all__：显式声明公开符号
__all__ = ["chat_with_ai", "stream_events"]
