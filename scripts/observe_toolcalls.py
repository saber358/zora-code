"""观察 tool_calls 字段结构：确认工具名/参数如何流式产出。"""

# sys：临时把 src 加入搜索路径
import sys

# 插入 src 目录
sys.path.insert(0, "src")

# chat_with_ai：流式对话入口
from coding_agent.chat.stream import chat_with_ai

# 遍历流式产出；问一个需要调用工具的问题
for chunk, meta in chat_with_ai("请列出当前目录下的文件"):
    # 只关心 agent 节点的 AI 消息块（工具调用发生在这里）
    node = meta.get("langgraph_node")
    tc = getattr(chunk, "tool_calls", None)
    if node == "agent" and tc:
        # 打印 chunk 类型、content、以及 tool_calls 结构
        print(f"[{type(chunk).__name__}] content={chunk.content!r} tool_calls={tc!r}")
