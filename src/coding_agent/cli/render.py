"""渲染模块：把结构化事件渲染为 Claude Code 风格的工具状态 UI。

UI 效果：
    思考阶段  ⠋ 思考中 Ns...               （带等待计时，Ns 为已等待秒数）
    工具预告  ⠋ Reading…                    （模型已决定调工具，参数未生成完）
    工具开始  ⠋ Reading README.md           （动画帧 + 动名词 + 参数）
    工具完成  ● Reading README.md           （绿点定格）
              ⎿  Read 85 lines             （一行结果摘要）
    全部完成  Searched for 2 patterns, read 8 files (ctrl+o to expand)

依赖：asyncio（后台计时任务）、time（思考耗时显示）。
"""

# asyncio：创建后台计时任务（每秒刷新"思考中 Ns..."）
import asyncio

# time：记录思考阶段起始时间
import time

# TextEvent / ToolStartEvent / ToolEndEvent：结构化事件类型
from coding_agent.chat.events import TextEvent, ToolPendingEvent, ToolStartEvent, ToolEndEvent
# stream_events：异步事件流入口
from coding_agent.chat.stream import stream_events
# ThinkingSpinner：终端动画（支持动态消息与绿点定格）
from coding_agent.cli.spinner import ThinkingSpinner
# GraphRecursionError：LangGraph 递归上限异常（用于友好提示）
from langgraph.errors import GraphRecursionError


# ============ 行数统计工具 ============

def _count_lines(text: str) -> int:
    """统计文本行数（空文本返回 0）。"""
    # 空文本直接返回 0；否则按换行拆分行数
    return len(text.splitlines()) if text else 0


# ============ 各工具的结果摘要函数（返回一行可读摘要）============

def _summarize_read(text: str) -> str:
    """read_file：统计读取的行数。"""
    return f"Read {_count_lines(text)} lines"


def _summarize_search(text: str) -> str:
    """grep：统计匹配行数（无匹配时返回 0）。"""
    # 无匹配或空结果时明确返回 0
    if not text or "无匹配" in text:
        return "Found 0 matches"
    return f"Found {_count_lines(text)} matches"


def _summarize_glob(text: str) -> str:
    """glob：统计匹配文件数。"""
    # 无匹配或空结果时明确返回 0
    if not text or "无匹配" in text:
        return "Found 0 files"
    return f"Found {_count_lines(text)} files"


def _summarize_list(text: str) -> str:
    """list_dir：统计目录条目数。"""
    # 空目录时明确返回 0
    if not text or "空目录" in text:
        return "0 items"
    return f"{_count_lines(text)} items"


def _summarize_write(text: str) -> str:
    """write_file：写文件（返回简短提示，不展开内容）。"""
    return "Written"


def _summarize_edit(text: str) -> str:
    """edit_file：从 diff 统计增删行数（+N -M）。"""
    # added：以 "+" 开头且非 "+++" 头的行数（新增行）
    added = sum(1 for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
    # removed：以 "-" 开头且非 "---" 头的行数（删除行）
    removed = sum(1 for line in text.splitlines() if line.startswith("-") and not line.startswith("---"))
    return f"Modified +{added} -{removed}"


def _summarize_shell(text: str) -> str:
    """run_shell：命令执行（显示输出行数）。"""
    return f"Ran command ({_count_lines(text)} lines)"


def _summarize_git_status(text: str) -> str:
    """git_status：统计变更文件数（无变更显示 Clean）。"""
    n = _count_lines(text)
    return f"{n} changed" if n else "Clean"


def _summarize_git_diff(text: str) -> str:
    """git_diff：统计 diff 行数。"""
    return f"{_count_lines(text)} diff lines"


def _summarize_git_branch(text: str) -> str:
    """git_branch：统计分支数。"""
    return f"{_count_lines(text)} branches"


def _summarize_git_commit(text: str) -> str:
    """git_commit：提交（返回简短提示）。"""
    return "Committed"


# ============ 工具元数据表 ============

# _TOOL_META：工具名 → (显示名, 主参数名, 摘要函数)
#   显示名   —— UI 中展示的友好名称（Read/Search/Bash...）
#   主参数名 —— 参数格式化时取哪个参数（None 表示无参数，如 git_status）
#   摘要函数 —— 把完整结果压缩成一行摘要
_TOOL_META = {
    "read_file":  ("Read",      "path",    _summarize_read),
    "write_file": ("Write",     "path",    _summarize_write),
    "edit_file":  ("Edit",      "path",    _summarize_edit),
    "list_dir":   ("List",      "path",    _summarize_list),
    "grep":       ("Search",    "pattern", _summarize_search),
    "glob":       ("Glob",      "pattern", _summarize_glob),
    "run_shell":  ("Bash",      "command", _summarize_shell),
    "git_status": ("GitStatus", None,      _summarize_git_status),
    "git_diff":   ("GitDiff",   None,      _summarize_git_diff),
    "git_branch": ("GitBranch", None,      _summarize_git_branch),
    "git_commit": ("GitCommit", "message", _summarize_git_commit),
}


# _VERB_MAP：工具名 → 进行中动名词（Reading/Searching/...），用于"进行中"状态显示
_VERB_MAP = {
    "read_file":  "Reading",
    "write_file": "Writing",
    "edit_file":  "Editing",
    "list_dir":   "Listing",
    "grep":       "Searching",
    "glob":       "Globbing",
    "run_shell":  "Running",
    "git_status": "Checking git status",
    "git_diff":   "Checking git diff",
    "git_branch": "Listing branches",
    "git_commit": "Committing",
}


def format_pending(name: str) -> str:
    """生成"进行中"状态文本（仅动名词 + 省略号）。

    参数：
        name : str —— 工具名

    返回：
        str —— 如 Reading…、Searching…
    """
    # verb：动名词（未知工具回退为原名）
    verb = _VERB_MAP.get(name, name)
    # 返回"动名词 + 省略号"
    return f"{verb}…"


def format_tool(name: str, args: dict) -> str:
    """把工具名 + 参数格式化为"进行中"显示文本（动名词 + 参数）。

    参数：
        name : str  —— 工具名（如 read_file）
        args : dict —— 工具参数（如 {"path": "README.md"}）

    返回：
        str —— 如 Reading README.md、Searching pattern: "src/**"、Checking git status
    """
    # verb：动名词（未知工具回退为原名）
    verb = _VERB_MAP.get(name, name)
    # 取主参数名；未知工具回退为 (name, None, None)
    _label, arg_key, _summary = _TOOL_META.get(name, (name, None, None))
    # 无主参数（如 git_status）：直接返回动名词
    if arg_key is None:
        return verb
    # value：主参数的值（缺省空字符串）
    value = args.get(arg_key, "")
    # pattern 类参数带"键名: 引号值"，其余（path/command/message）直接显示值
    if arg_key == "pattern":
        return f'{verb} {arg_key}: "{value}"'
    return f"{verb} {value}"


def summarize(name: str, output: str) -> str:
    """生成工具结果的一行摘要。

    参数：
        name   : str —— 工具名
        output : str —— 工具完整结果文本

    返回：
        str —— 一行摘要（如 Read 85 lines）
    """
    # 取摘要函数；未知工具回退为按行数统计
    _label, _arg_key, fn = _TOOL_META.get(name, (name, None, lambda t: f"{_count_lines(t)} lines"))
    # 调用摘要函数
    return fn(output)


# ============ 汇总 ============

# _SUMMARY_PHRASES：工具名 → 汇总短语生成函数（lambda 处理单复数），按此顺序拼装
_SUMMARY_PHRASES = [
    ("grep",       lambda n: f"Searched for {n} {'pattern' if n == 1 else 'patterns'}"),
    ("glob",       lambda n: f"Globbed {n} {'pattern' if n == 1 else 'patterns'}"),
    ("read_file",  lambda n: f"read {n} {'file' if n == 1 else 'files'}"),
    ("list_dir",   lambda n: f"Listed {n} {'dir' if n == 1 else 'dirs'}"),
    ("write_file", lambda n: f"Wrote {n} {'file' if n == 1 else 'files'}"),
    ("edit_file",  lambda n: f"Edited {n} {'file' if n == 1 else 'files'}"),
    ("run_shell",  lambda n: f"Ran {n} {'command' if n == 1 else 'commands'}"),
    ("git_status", lambda n: f"checked git status {n} {'time' if n == 1 else 'times'}"),
    ("git_diff",   lambda n: f"checked git diff {n} {'time' if n == 1 else 'times'}"),
    ("git_branch", lambda n: f"listed branches {n} {'time' if n == 1 else 'times'}"),
    ("git_commit", lambda n: f"made {n} {'commit' if n == 1 else 'commits'}"),
]


def render_summary(counts: dict) -> str:
    """根据本轮工具调用计数生成汇总行（无工具调用返回空串）。

    参数：
        counts : dict —— 工具名 → 调用次数

    返回：
        str —— 如 "Searched for 2 patterns, read 8 files (ctrl+o to expand)"
    """
    # parts：非零计数的短语列表
    parts = []
    # 按固定顺序遍历短语生成函数
    for tool_name, make_phrase in _SUMMARY_PHRASES:
        # n：该工具的调用次数（缺省 0）
        n = counts.get(tool_name, 0)
        # 仅拼装调用过的工具
        if n:
            parts.append(make_phrase(n))
    # 无工具调用则返回空串（调用方不显示汇总）
    if not parts:
        return ""
    # 逗号连接 + 展开提示
    return ", ".join(parts) + " (ctrl+o to expand)"


# ============ 渲染主循环 ============

async def render_stream(user_input: str) -> list:
    """消费事件流，渲染工具状态 UI，并返回本轮完整工具结果（供 ctrl+o 展开）。

    参数：
        user_input : str —— 用户输入

    返回：
        list —— 本轮每个工具的 (工具名, 完整结果) 列表。
    """
    # counts：本轮工具调用计数（用于汇总）
    counts = {}
    # tool_outputs：本轮完整工具结果（供 ctrl+o 展开）
    tool_outputs = []
    # spinner：当前动画（思考中 / 工具执行中），单实例复用，动态更换文案
    spinner = None
    # thinking_start：当前"思考"阶段的起始时间（用于计时显示）
    thinking_start = time.time()
    # ticker：每秒刷新"思考中 Ns..."文案的后台任务
    ticker = None

    async def _tick_thinker() -> None:
        """后台任务：每秒把"思考中..."更新为"思考中 Ns..."，让等待有感知。"""
        # 无限循环，每秒一次
        while True:
            await asyncio.sleep(1)
            # 仅当动画仍在且处于思考状态（文案含"思考中"）时更新计时
            if spinner is not None and "思考中" in spinner.message:
                # elapsed：已等待的整秒数
                elapsed = int(time.time() - thinking_start)
                spinner.set_message(f"思考中 {elapsed}s...")

    try:
        # 启动"思考中"动画
        spinner = ThinkingSpinner("思考中...").start()
        # 启动计时刷新任务
        ticker = asyncio.create_task(_tick_thinker())
        # 异步遍历结构化事件流
        async for event in stream_events(user_input):
            # ---- AI 文本片段 ----
            if isinstance(event, TextEvent):
                # 结束当前动画并清行（有实际文本输出了）；判空避免连续文本块时重复 stop
                if spinner is not None:
                    spinner.stop()
                    spinner = None
                # 直接打印文本片段（不换行，逐 token 累加）
                print(event.content, end="", flush=True)

            # ---- 工具调用预告（模型已决定调工具，参数未生成完）----
            elif isinstance(event, ToolPendingEvent):
                # 把动画文案切换为"动名词…"（如 Reading…）
                if spinner is None:
                    spinner = ThinkingSpinner("").start()
                spinner.set_message(format_pending(event.name))

            # ---- 工具调用开始 ----
            elif isinstance(event, ToolStartEvent):
                # 把动画文案切换为"工具名 + 参数"（动画未启动则先启动）
                if spinner is None:
                    spinner = ThinkingSpinner("").start()
                spinner.set_message(format_tool(event.name, event.args))

            # ---- 工具调用结束 ----
            elif isinstance(event, ToolEndEvent):
                # 定格为绿点 + 工具名，并换行
                if spinner is not None:
                    spinner.stop_with_dot()
                    spinner = None
                # 计数
                counts[event.name] = counts.get(event.name, 0) + 1
                # 保存完整结果（供 ctrl+o 展开）
                tool_outputs.append((event.name, event.output))
                # 打印一行摘要（默认带换行，摘要后另起一行）
                print(f"  ⎿  {summarize(event.name, event.output)}")
                # 重置思考计时起点（新一轮思考从 0 计）
                thinking_start = time.time()
                # 重新启动"思考中"动画，等待下一轮输出
                spinner = ThinkingSpinner("思考中...").start()
    except GraphRecursionError:
        # 达到递归上限：给用户友好提示而非堆栈
        print("\n⚠ 已达到最大工具调用步数（recursion_limit），任务可能过于复杂或未收敛；可增大 RECURSION_LIMIT 后重试。")
    finally:
        # 取消计时任务（避免残留后台任务）
        if ticker is not None:
            ticker.cancel()
        # 无论成功/异常都清理动画（幂等）
        if spinner is not None:
            spinner.stop()
    # 正常完成后打印汇总行
    line = render_summary(counts)
    # 有工具调用才打印汇总
    if line:
        print(f"\n{line}")
    else:
        # 无工具调用（纯对话）：AI 文本以无换行结尾，补一个换行，让下一个提示符从新行开始
        print()
    # 返回完整工具结果（供展开）
    return tool_outputs
