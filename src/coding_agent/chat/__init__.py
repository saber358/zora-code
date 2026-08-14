"""对话包：对外提供稳定的流式对话接口。

对外暴露：
    chat_with_ai : 输入用户消息，返回流式消息块迭代器
"""

# 导出对话入口函数
from coding_agent.chat.main import chat_with_ai

# __all__：显式声明公开符号
__all__ = ["chat_with_ai"]
