"""端到端冒烟测试：真实调用一次 Agent，验证模型接入与流式协议。

运行：python scripts/smoke_chat.py
说明：需要有效的 OPENAI_API_KEY / OPENAI_BASE_URL（.env 已配置）。
"""

# sys：临时把 src 加入模块搜索路径
import sys

# time：用于超时保护与耗时统计
import time

# 把项目 src 目录插入搜索路径最前面
sys.path.insert(0, "src")

# chat_with_ai：流式对话入口
from coding_agent.chat.stream import chat_with_ai

# start：记录开始时间（用于超时保护与耗时统计）
start = time.time()
# count：收到的内容块计数
count = 0

try:
    # 流式遍历 (chunk, metadata) 元组；问一个无需工具的简单问题
    for chunk, _meta in chat_with_ai("请用一句话介绍你自己"):
        # text：从 chunk 取出文本内容（工具调用阶段可能为空字符串）
        text = getattr(chunk, "content", "")
        # 有内容才打印（不换行，立即刷新）
        if text:
            print(text, end="", flush=True)
            count += 1
        # 超时保护：超过 90 秒强制中断，避免挂死
        if time.time() - start > 90:
            print("\n[超时截断]")
            break
    # 打印完成统计
    print(f"\n[完成] 收到 {count} 个内容块，耗时 {time.time() - start:.1f}s")
except Exception as e:  # 捕获所有异常
    # 打印失败信息与耗时
    print(f"\n[失败] {type(e).__name__}: {e}（耗时 {time.time() - start:.1f}s）")
