"""CLI 交互循环模块：读取用户输入，调用 Agent 并流式打印回复。

迁移说明：原 cli/main.py 需手动向 sys.path 插入项目根目录才能找到包。
现采用 src 布局 + pyproject 安装后，包已可被正常导入，无需 sys.path 处理。
"""

# PromptSession：prompt_toolkit 的交互输入会话（支持历史、编辑等）
from prompt_toolkit import PromptSession
# CursorShape：光标形状枚举（用于设置输入光标为闪烁竖条）
from prompt_toolkit.cursor_shapes import CursorShape

# print_banner：启动横幅打印函数
from coding_agent.cli import print_banner
# ThinkingSpinner：模型思考期间的终端动画
from coding_agent.cli.spinner import ThinkingSpinner
# chat_with_ai：流式对话入口
from coding_agent.chat.main import chat_with_ai


def run() -> None:
    """启动交互式 REPL 主循环（打印横幅 → 循环读取输入 → 流式输出回复）。"""
    # 打印启动横幅（模型名 + 工作目录 + 版本）
    print_banner()

    # session：创建 prompt_toolkit 会话，提示符为 "> "
    session = PromptSession("> ")

    # while True：无限循环，直到用户 Ctrl+C / Ctrl+D 退出
    while True:
        # 阻塞读取一行用户输入；cursor 指定光标为闪烁竖条（BLINKING_BEAM）
        user_input = session.prompt(cursor=CursorShape.BLINKING_BEAM)

        # spinner：启动"思考中"动画（后台线程）
        spinner = ThinkingSpinner().start()
        try:
            # 遍历流式返回的 (chunk, _) 元组
            for chunk, _ in chat_with_ai(user_input):
                # 收到首个消息块即停止动画（幂等）
                spinner.stop()
                # 打印文本片段，end="" 不换行，flush=True 立即刷新
                print(chunk.content, end="", flush=True)
        finally:
            # 无论成功/异常都停止动画（幂等）
            spinner.stop()
            # 打印换行，避免下一个提示符紧跟在同一行
            print()


# 直接运行本文件时的入口（python -m coding_agent.cli.main）
if __name__ == "__main__":
    # 启动交互循环
    run()
