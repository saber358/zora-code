"""代码检索工具：正则搜索（grep）与文件名匹配（glob）。

P1 采用 Python 标准库实现（无外部依赖、跨平台稳定）；
P2 可切换为 ripgrep 以获得更快的检索性能。
"""

# re：正则表达式模块（grep 用）
import re

# tool：LangChain 工具装饰器
from langchain_core.tools import tool

# settings：全局配置单例（提供 workspace_root）
from coding_agent.config.settings import settings
# resolve_workspace_path：工作区路径解析
from coding_agent.tools._base import resolve_workspace_path


@tool
def grep(pattern: str, path: str = ".", include: str | None = None) -> str:
    """Search file contents with a regex pattern. Returns matching lines with line numbers."""
    # root：搜索的起始目录（解析并校验后的绝对路径）
    root = resolve_workspace_path(path)
    # regex：预编译正则表达式，提升多次匹配性能
    regex = re.compile(pattern)
    # files：待扫描文件集合；include 为 None 时递归所有文件，否则只匹配指定 glob
    files = root.rglob("*") if include is None else root.rglob(include)
    # results：匹配结果行列表
    results = []
    # 遍历每个候选文件
    for f in files:
        # 跳过非文件（如目录）
        if not f.is_file():
            continue
        # 尝试读取文件；失败（如二进制/无权限）则跳过该文件
        try:
            # 逐行读取（errors="ignore" 跳过非法字节）
            for line_no, line in enumerate(
                f.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1  # 行号从 1 开始
            ):
                # 若该行匹配正则
                if regex.search(line):
                    # 相对路径 + 行号 + 行内容（去首尾空白），追加到结果
                    results.append(f"{f.relative_to(settings.workspace_root)}:{line_no}: {line.strip()}")
        except Exception:
            # 读取异常则忽略，继续下一个文件
            continue
    # 返回最多前 200 条，避免结果过大撑爆上下文
    return "\n".join(results[:200]) if results else "(无匹配)"


@tool
def glob(pattern: str) -> str:
    """Find files whose paths match a glob pattern, e.g. '**/*.py' or 'src/**/*.js'."""
    # root：工作区根目录
    root = settings.workspace_root
    # matches：匹配到的文件相对路径列表（root.glob 支持 ** 递归匹配）
    matches = [
        str(p.relative_to(root))  # 转成相对路径字符串
        for p in root.glob(pattern)  # 遍历匹配项
        if p.is_file()  # 只保留文件
    ]
    # 返回换行连接的结果，无匹配则提示
    return "\n".join(matches) if matches else "(无匹配)"
