"""CLI 交互循环模块：读取用户输入，调用 Agent 并流式打印回复。

输出策略（本次修复）：
    - 工具调用"隐形"问题：模型发起工具调用时（tool_calls 非空），打印"⚙ 调用工具 X"。
    - spinner"过早停"问题：仅当出现可见内容（工具提示/工具结果/AI 文本）时才停动画，
      纯空 chunk（模型在生成工具参数）时保持动画继续转。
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


def render_stream(user_input: str) -> None:
    """消费一轮对话的流式输出，按策略打印（含 spinner 动画与工具调用提示）。

    参数：
        user_input : str —— 用户输入的自然语言消息
    """
    # spinner：启动"思考中"动画（后台线程）
    spinner = ThinkingSpinner().start()
    # announced：本轮已提示过的工具名集合（避免流式重复提示同一工具）
    announced = set()
    # saw_tool_output：本轮是否已打印过工具结果（用于在 AI 回答前补换行，避免粘连）
    saw_tool_output = False
    try:
        # 遍历流式返回的 (chunk, meta) 元组
        for chunk, meta in chat_with_ai(user_input):
            # content：消息块的文本内容（AI 回答片段 / 工具结果）
            content = getattr(chunk, "content", "")
            # tool_calls：AI 消息块携带的工具调用信息（工具名/参数）；非工具调用时为 None
            tool_calls = getattr(chunk, "tool_calls", None)
            # node：消息来源节点（"agent"=模型，"tools"=工具执行）
            node = meta.get("langgraph_node") if isinstance(meta, dict) else None

            # ---- 情况 1：模型正在发起工具调用（tool_calls 非空，content 通常为空）----
            if tool_calls:
                # 遍历本次携带的每个工具调用项
                for tc in tool_calls:
                    # name：工具名（仅首个 chunk 非空，后续 chunk 为空字符串）
                    name = tc.get("name") if isinstance(tc, dict) else None
                    # 仅当工具名非空且首次出现时才提示（避免流式重复）
                    if name and name not in announced:
                        # 记录已提示的工具名
                        announced.add(name)
                        # 有可见反馈了，停掉动画
                        spinner.stop()
                        # 换行后打印"⚙ 调用工具 X ..."提示（end="" 光标停在末尾等待结果）
                        print(f"\n⚙ 调用工具 {name} ...", end="", flush=True)
                # 工具调用阶段不打印 content（其本身为空），跳过
                continue

            # ---- 情况 2：工具执行结果（来自 tools 节点，content 为工具返回文本）----
            if node == "tools" and content:
                # 有结果了，停掉动画
                spinner.stop()
                # 标记已打印工具结果（供后续 AI 回答前补换行）
                saw_tool_output = True
                # 换行后打印工具结果（与工具提示分行展示）
                print(f"\n{content}", end="", flush=True)
                continue

            # ---- 情况 3：模型回答文本（有内容才停动画并打印）----
            if content:
                # 真正开始输出文本了，停掉动画
                spinner.stop()
                # 若本轮此前打印过工具结果，先在回答前补一个换行，避免与工具结果粘连
                if saw_tool_output:
                    print("\n", end="", flush=True)
                    saw_tool_output = False
                # 打印文本片段，end="" 不换行，flush=True 立即刷新
                print(content, end="", flush=True)
    finally:
        # 无论成功/异常都停止动画（幂等）
        spinner.stop()
        # 打印换行，避免下一个提示符紧跟在同一行
        print()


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
        # 消费本轮流式输出并打印
        render_stream(user_input)


# 直接运行本文件时的入口（python -m coding_agent.cli.main）
if __name__ == "__main__":
    # 启动交互循环
    run()
