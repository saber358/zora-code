"""观察 on_chat_model_stream 阶段 tool_calls 的分片结构（带参数场景）。"""

# sys：临时把 src 加入搜索路径
import sys

# asyncio：运行异步事件流
import asyncio

# 插入 src 目录
sys.path.insert(0, "src")

# agent：LangGraph 状态机单例
from coding_agent.agent.graph import agent


async def main() -> None:
    """观察模型流式生成 tool_calls 时，chunk.tool_calls 如何分片累积。"""
    # 遍历底层事件流；问一个带参数的工具调用（读取 README.md）
    async for event in agent.astream_events(
        {"messages": [{"role": "user", "content": "读取 README.md 文件"}]},
        version="v2",
    ):
        # 只看模型流式事件
        if event["event"] == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            # tc：该 chunk 携带的 tool_calls（可能分片）
            tc = getattr(chunk, "tool_calls", None)
            # 只打印携带 tool_calls 的 chunk
            if tc:
                print(f"tool_calls={tc!r}")


# 运行异步主函数
asyncio.run(main())
