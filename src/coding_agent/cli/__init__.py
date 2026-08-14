"""CLI 包：终端界面（启动横幅、版本信息、交互循环、spinner）。

对外暴露：
    print_banner      : 打印 Codex 风格启动横幅
    render_banner     : 渲染横幅字符串（便于测试）
    get_model_name    : 返回当前模型名
"""

# os：用于获取当前工作目录（getcwd）
import os
# sys：用于把标准流切换到 UTF-8 编码（避免 Unicode 字符崩溃）
import sys

# settings：全局配置单例，提供当前模型名（来自 OPENAI_MODEL 或默认值）
from coding_agent.config.settings import settings


def _configure_console() -> None:
    """把标准输出/错误流切换到 UTF-8 编码，避免 ⚙、盲文字符在 GBK 下崩溃。"""
    # 遍历 stdout 与 stderr 两个标准流
    for stream in (sys.stdout, sys.stderr):
        # reconfigure：Python 3.7+ 提供的运行时重配置方法（某些受限环境可能没有）
        reconfigure = getattr(stream, "reconfigure", None)
        # 若支持 reconfigure 则切换编码为 UTF-8，errors="replace" 避免无法编码时崩溃
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


# 模块导入时立即配置（import coding_agent.cli 即生效）
_configure_console()

# APP_NAME：应用显示名称（横幅第一行）
APP_NAME = "LangChain Agent"
# VERSION：版本号（与 pyproject.toml 的 version 保持一致）
VERSION = "0.1.0"

# _DEFAULT_MODEL：模型名兜底默认值（当 settings 未覆盖时使用）
_DEFAULT_MODEL = "gpt-5.5"

# _MODEL_HINT：横幅右侧的操作提示文案
_MODEL_HINT = "/model to change"
# _BOX_WIDTH：横幅框内的基准宽度（对齐参考值）
_BOX_WIDTH = 45


def get_model_name() -> str:
    """返回当前使用的模型名（从全局配置读取，可被 OPENAI_MODEL 覆盖）。"""
    # 直接返回 settings.model_name（已含 OPENAI_MODEL 环境变量覆盖逻辑）
    return settings.model_name


def render_banner(model: str | None = None, directory: str | None = None) -> str:
    """渲染 Codex 风格的启动横幅，返回多行字符串。

    参数：
        model     : 要显示的模型名（None 则取全局配置）
        directory : 要显示的工作目录（None 则取当前工作目录）

    返回：
        str —— 完整横幅字符串（含边框、多行）。
    """
    # model：未显式传入时回退到全局配置的模型名
    model = model or get_model_name()
    # directory：未显式传入时回退到进程当前工作目录
    directory = directory or os.getcwd()

    # model_left：横幅中的"模型"行左侧文本（"model:     " 后接模型名，冒号后固定 5 空格对齐）
    model_left = f"model:     {model}"
    # lines：横幅内部的行内容列表（不含边框）
    lines = [
        f">_ {APP_NAME} (v{VERSION})",  # 第 0 行：应用名 + 版本
        "",                             # 第 1 行：空行（分隔）
        model_left,                     # 第 2 行：模型信息（后续会追加右侧提示）
        f"directory: {directory}",      # 第 3 行：工作目录
    ]

    # width：横幅内容宽度，取基准宽度与各行最大长度中的较大者（保证目录过长时能容纳）
    width = max(_BOX_WIDTH, max(len(line) for line in lines))

    # 重写第 2 行：模型行左对齐后，右侧补上操作提示（"/model to change"）
    lines[2] = model_left.ljust(width - len(_MODEL_HINT)) + _MODEL_HINT

    # top：顶部边框（╭ + 横线 + ╮，横线数量为 width+2，留出左右各一个空格边距）
    top = "╭" + "─" * (width + 2) + "╮"
    # bottom：底部边框（╰ + 横线 + ╯）
    bottom = "╰" + "─" * (width + 2) + "╯"

    # parts：最终输出行的收集列表，先放入顶部边框
    parts = [top]
    # 遍历每行内容，包裹左右边框"│ "与" │"，并左对齐到 width
    parts.extend(f"│ {line.ljust(width)} │" for line in lines)
    # 追加底部边框
    parts.append(bottom)
    # 用换行符连接所有行，返回完整横幅字符串
    return "\n".join(parts)


def print_banner() -> None:
    """打印启动横幅到标准输出。"""
    # 渲染横幅字符串后直接打印
    print(render_banner())
