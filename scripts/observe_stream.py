"""观察流式输出格式：打印每个 chunk 的类型、内容、来源节点。"""

# sys：临时把 src 加入搜索路径
import sys

# 插入 src 目录
sys.path.insert(0, "src")

# chat_with_ai：流式对话入口
from coding_agent.chat.stream import chat_with_ai

# 遍历流式产出的 (chunk, metadata) 元组；问一个需要调用工具的问题
for chunk, meta in chat_with_ai("请列出当前目录下的文件"):
    # 打印：chunk 类型名、来源节点、content 内容（repr 以便看清空串/换行）
    print(f"[{type(chunk).__name__}] node={meta.get('langgraph_node')} content={chunk.content!r}")
