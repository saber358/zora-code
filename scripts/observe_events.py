"""观察 astream_events 事件结构：确认 on_tool_start/on_tool_end 的字段。"""

# sys：临时把 src 加入搜索路径
import sys

# asyncio：运行异步事件流
import asyncio

# 插入 src 目录
sys.path.insert(0, "src")

# agent：LangGraph 状态机单例
from coding_agent.agent.graph import agent


async def main() -> None:
    """消费 astream_events 事件流，打印工具相关事件的关键字段。"""
    # 事件流：问一个带参数的工具调用（读取 README.md）
    async for event in agent.astream_events(
        {"messages": [{"role": "user", "content": "读取 README.md 文件并总结"}]},
        version="v2",
    ):
        # kind：事件类型（on_tool_start / on_tool_end / on_chat_model_stream 等）
        kind = event["event"]
        # 只关心工具开始/结束两类事件
        if kind in ("on_tool_start", "on_tool_end"):
            # name：工具名
            name = event.get("name")
            # data：事件负载（input=参数，output=结果）
            data = event.get("data", {})
            print(f"[{kind}] name={name}")
            if kind == "on_tool_start":
                print(f"   input={data.get('input')!r}")
            else:
                out = data.get("output")
                print(f"   output={out!r}")


# 运行异步主函数
asyncio.run(main())
