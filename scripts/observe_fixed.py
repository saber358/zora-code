"""验证修复后的流式输出：观察工具调用提示与文本打印效果。"""

# sys：临时把 src 加入搜索路径
import sys

# 插入 src 目录
sys.path.insert(0, "src")

# render_stream：修复后的流式消费函数
from coding_agent.cli.main import render_stream

# 问一个需要调用工具的问题，观察完整输出
render_stream("请列出当前目录下的文件")
