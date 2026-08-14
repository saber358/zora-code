"""文件系统工具：读取、写入、精确编辑、列出目录。

所有路径均通过 resolve_workspace_path 约束在工作区根目录内。
这些工具使用 @tool 装饰器，docstring 会作为 LLM 的工具描述。
"""

# difflib：用于生成编辑前后的统一 diff（unified_diff）
import difflib

# tool：LangChain 的工具装饰器（将普通函数包装为 LLM 可调用的 Tool）
from langchain_core.tools import tool

# resolve_workspace_path：工作区路径解析与越界校验
from coding_agent.tools._base import resolve_workspace_path


@tool
def read_file(path: str) -> str:
    """Read a UTF-8 text file and return its content. Use this before editing a file."""
    # p：解析并校验后的安全绝对路径
    p = resolve_workspace_path(path)
    # 读取文件内容；encoding=utf-8，errors="replace" 遇到非法字节用替换符而非抛异常
    return p.read_text(encoding="utf-8", errors="replace")


@tool
def write_file(path: str, content: str) -> str:
    """Create a new file or fully overwrite an existing file with the given content."""
    # p：解析并校验后的安全绝对路径
    p = resolve_workspace_path(path)
    # 确保父目录存在（exist_ok=True 表示已存在也不报错），支持写入深层新文件
    p.parent.mkdir(parents=True, exist_ok=True)
    # 写入内容（覆盖式），encoding=utf-8
    p.write_text(content, encoding="utf-8")
    # 返回确认信息：路径 + 字符数
    return f"已写入 {path}（{len(content)} 字符）"


@tool
def edit_file(path: str, old_string: str, new_string: str) -> str:
    """Replace an exact string in a file. old_string must appear exactly once."""
    # p：解析并校验后的安全绝对路径
    p = resolve_workspace_path(path)
    # text：读取文件原始内容
    text = p.read_text(encoding="utf-8", errors="replace")
    # 若 old_string 完全不存在，直接返回错误（不做任何修改）
    if old_string not in text:
        return f"错误：未找到待替换文本。"
    # 若 old_string 出现多次，要求提供更精确上下文（避免误替换）
    if text.count(old_string) > 1:
        return f"错误：待替换文本出现 {text.count(old_string)} 次，请提供更精确的上下文。"
    # new_text：把首次（也是唯一一次）出现的 old_string 替换为 new_string
    new_text = text.replace(old_string, new_string, 1)
    # 写回文件
    p.write_text(new_text, encoding="utf-8")
    # diff：生成编辑前后的统一 diff（splitlines 保留行结构，lineterm 不追加额外换行）
    diff = difflib.unified_diff(
        text.splitlines(),     # 旧内容按行拆分
        new_text.splitlines(), # 新内容按行拆分
        fromfile=path,         # diff 头部的旧文件名
        tofile=path,           # diff 头部的新文件名
        lineterm="",           # 不在每行后追加换行（由 join 控制）
    )
    # 返回 diff 文本供 Agent 与用户查看变更
    return "\n".join(diff)


@tool
def list_dir(path: str = ".") -> str:
    """List the files and directories directly under a path. Directories end with '/'."""
    # p：解析并校验后的安全绝对路径（默认 "." 即工作区根目录）
    p = resolve_workspace_path(path)
    # entries：目录下所有条目，按名称排序（保证输出稳定）
    entries = sorted(p.iterdir(), key=lambda e: e.name)
    # lines：结果行列表，目录名追加 "/" 后缀以区分
    lines = []
    # 遍历每个条目
    for entry in entries:
        # 是目录则加 "/" 后缀，否则原样
        suffix = "/" if entry.is_dir() else ""
        # 追加 "名称 + 后缀" 到结果
        lines.append(entry.name + suffix)
    # 有结果则换行连接，否则返回空目录提示
    return "\n".join(lines) if lines else "(空目录)"
