"""验证 Claude Code 风格 UI：观察工具状态行、摘要、汇总。"""

# sys：临时把 src 加入搜索路径
import sys

# asyncio：运行异步渲染
import asyncio

# 插入 src 目录
sys.path.insert(0, "src")

# render_stream：新 UI 渲染入口
from coding_agent.cli.render import render_stream


async def main() -> None:
    """渲染一轮需要工具调用的对话。"""
    # 问一个需要调用工具的问题
    await render_stream("请列出当前目录下的文件")


# 运行异步主函数
asyncio.run(main())
