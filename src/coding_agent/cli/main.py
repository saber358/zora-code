"""CLI 交互循环模块：读取用户输入，调用 Agent 并渲染工具状态 UI。"""

# asyncio：驱动异步主循环（prompt_async 与事件流都是异步的）
import asyncio

# PromptSession：prompt_toolkit 的交互输入会话
from prompt_toolkit import PromptSession
# CursorShape：光标形状枚举（设置输入光标为闪烁竖条）
from prompt_toolkit.cursor_shapes import CursorShape
# KeyBindings：自定义按键绑定（ctrl+o 展开完整工具结果）
from prompt_toolkit.key_binding import KeyBindings
# patch_stdout：在 prompt 上方安全打印，避免破坏输入行渲染
from prompt_toolkit.patch_stdout import patch_stdout
# Style：prompt_toolkit 样式对象（用户输入用蓝底白字，与 AI 回复形成反转对比）
from prompt_toolkit.styles import Style

# print_banner：启动横幅打印函数
from coding_agent.cli import print_banner
# render_stream：渲染一轮对话的工具状态 UI，返回完整工具结果
from coding_agent.cli.render import render_stream


# _last_tool_outputs：模块级变量，保存上一轮的完整工具结果列表（供 ctrl+o 展开）
_last_tool_outputs: list = []

# _INPUT_STYLE：用户输入区的样式（蓝底白字）
#   prompt —— 提示符（"> "）样式：蓝底亮白字加粗
#   ""     —— 输入缓冲区的文字样式：蓝底亮白字
# 与 AI 回复的默认样式（黑底白字）形成"背景色/文字色反转"的视觉区分
_INPUT_STYLE = Style.from_dict({
    "prompt": "bg:#005faf fg:#ffffff bold",  # 提示符：蓝底 + 白字 + 粗体
    "": "bg:#005faf fg:#ffffff",             # 输入文字：蓝底 + 白字
})


def _make_key_bindings() -> KeyBindings:
    """构造按键绑定：ctrl+o 展开上一轮被隐藏的完整工具结果。

    返回：
        KeyBindings —— 已注册 ctrl+o 的按键绑定对象。
    """
    # kb：按键绑定容器
    kb = KeyBindings()

    # 注册 ctrl+o（Control-O）按键
    @kb.add("c-o")
    def _(event):
        # patch_stdout：让 print 在 prompt 输入行的上方输出，结束后恢复输入行
        with patch_stdout():
            # 没有可展开内容时给出提示
            if not _last_tool_outputs:
                print("\n(无可展开的工具结果)")
            else:
                # 逐条打印上一轮的完整工具结果
                print()
                for name, output in _last_tool_outputs:
                    # 打印工具名分隔线
                    print(f"───── {name} ─────")
                    # 打印完整结果文本
                    print(output)
                # 展开后清空，避免重复展开同一批内容
                _last_tool_outputs.clear()
    # 返回按键绑定
    return kb


async def run_async() -> None:
    """异步 REPL 主循环：打印横幅 → 循环读取输入 → 渲染流式输出。"""
    # 打印启动横幅
    print_banner()

    # session：交互输入会话，绑定 ctrl+o 展开、蓝底白字输入样式，提示符为 "> "
    session = PromptSession(
        "> ",
        key_bindings=_make_key_bindings(),  # ctrl+o 展开完整工具结果
        style=_INPUT_STYLE,                 # 输入区蓝底白字（与 AI 回复区分）
    )

    # try：捕获退出信号（Ctrl+C / Ctrl+D），优雅退出而不打印堆栈
    try:
        # while True：无限循环，直到用户退出
        while True:
            # 异步阻塞读取一行输入；cursor 指定闪烁竖条光标
            user_input = await session.prompt_async(cursor=CursorShape.BLINKING_BEAM)
            # 输入完成后换行：AI 输出（动画/工具状态/回答）从新的一行开始，与蓝底输入行分开
            print()
            # 渲染本轮输出，返回完整工具结果列表
            outputs = await render_stream(user_input)
            # 把本轮完整结果合并进模块级列表（供 ctrl+o 展开）
            _last_tool_outputs.extend(outputs)
    except KeyboardInterrupt:
        # Ctrl+C：打印告别语后正常退出（返回码 0，不打印堆栈）
        print("\n再见，Zora 期待与你重逢")
    except EOFError:
        # Ctrl+D（EOF）：同样优雅退出
        print("\n再见，Zora 期待与你重逢")


def run() -> None:
    """同步入口：用 asyncio.run 驱动异步主循环。"""
    # asyncio.run 创建事件循环并运行 run_async，直至退出
    asyncio.run(run_async())


# 直接运行本文件时的入口（python -m coding_agent.cli.main）
if __name__ == "__main__":
    # 启动交互循环
    run()
