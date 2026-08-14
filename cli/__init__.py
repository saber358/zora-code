"""CLI 入口:启动横幅与版本信息。

模仿 OpenAI Codex CLI 的启动界面,在终端打印一个
带边框的初始化横幅。
"""

import os

APP_NAME = "LangChain Agent"
VERSION = "0.1.0"

_MODEL_ENV = "OPENAI_MODEL"
_DEFAULT_MODEL = "gpt-5.5"

_MODEL_HINT = "/model to change"
_BOX_WIDTH = 45  # 与 codex 一致的框内宽度


def get_model_name() -> str:
    """返回当前使用的模型名,可被 OPENAI_MODEL 环境变量覆盖。"""
    return os.getenv(_MODEL_ENV, _DEFAULT_MODEL)


def render_banner(model: str | None = None, directory: str | None = None) -> str:
    """渲染 codex 风格的启动横幅,返回多行字符串。"""
    model = model or get_model_name()
    directory = directory or os.getcwd()

    model_left = f"model:     {model}"
    lines = [
        f">_ {APP_NAME} (v{VERSION})",
        "",
        model_left,
        f"directory: {directory}",
    ]

    # 宽度固定为 _BOX_WIDTH,目录路径更长时再扩展
    width = max(_BOX_WIDTH, max(len(line) for line in lines))

    lines[2] = model_left.ljust(width - len(_MODEL_HINT)) + _MODEL_HINT

    top = "╭" + "─" * (width + 2) + "╮"
    bottom = "╰" + "─" * (width + 2) + "╯"

    parts = [top]
    parts.extend(f"│ {line.ljust(width)} │" for line in lines)
    parts.append(bottom)
    return "\n".join(parts)


def print_banner() -> None:
    """打印启动横幅。"""
    print(render_banner())
