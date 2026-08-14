import os
import sys

from prompt_toolkit import PromptSession
from prompt_toolkit.cursor_shapes import CursorShape

# 以脚本方式运行 (python cli/main.py) 时,把项目根目录加入 sys.path,
# 否则找不到 cli 包;用 python -m cli.main 运行则此步无副作用。
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cli import print_banner
from cli.spinner import ThinkingSpinner
from agent_core.chat.main import chat_with_ai
if __name__ == "__main__":
    print_banner()

    session = PromptSession("> ")

    while True:
        user_input = session.prompt(cursor=CursorShape.BLINKING_BEAM)
        spinner = ThinkingSpinner().start()
        try:
            # stream_mode="messages" 产出 (消息块, 元数据) 元组
            for chunk, _ in chat_with_ai(user_input):
                spinner.stop()  # 收到首个 chunk 即停掉动画并清行(幂等)
                print(chunk.content, end="", flush=True)
        finally:
            spinner.stop()
            print()  # 换行,避免下一个提示符紧跟在同一行
