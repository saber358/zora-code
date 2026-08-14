"""诊断：记录事件流时间线，定位"一直思考中"的原因。"""

# sys：临时把 src 加入搜索路径
import sys

# asyncio / time：运行异步流并计时
import asyncio
import time

# 插入 src 目录
sys.path.insert(0, "src")

# stream_events：结构化事件流
from coding_agent.chat.stream import stream_events


async def main() -> None:
    """跑一个需要工具的问题，打印每个事件的时间戳。"""
    # start：起始时间
    start = time.time()
    # 问一个需要调用工具的问题
    async for event in stream_events("列出当前目录下的文件"):
        # elapsed：距起始的秒数
        elapsed = time.time() - start
        # 打印时间 + 事件类型 + 关键字段
        detail = getattr(event, "name", "") or ""
        if hasattr(event, "content") and len(event.content) < 30:
            detail = repr(event.content)
        print(f"[{elapsed:6.2f}s] {type(event).__name__} {detail}", flush=True)
    # 打印总耗时
    print(f"[{time.time() - start:6.2f}s] 结束")


# 运行
asyncio.run(main())
