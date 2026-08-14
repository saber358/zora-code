"""Git 工具：查看状态/差异/分支，以及提交变更。

所有 git 命令都在 workspace_root 目录下执行，避免误操作其他仓库。
"""

# subprocess：调用 git 命令行
import subprocess

# tool：LangChain 工具装饰器
from langchain_core.tools import tool

# settings：全局配置单例（提供 workspace_root）
from coding_agent.config.settings import settings


def _git(args: list[str]) -> str:
    """执行一条 git 子命令并返回合并输出。

    参数：
        args : list[str] —— git 子命令参数列表（不含 "git" 本身）

    返回：
        str —— 合并后的 stdout + stderr（去除首尾空白）。
    """
    # result：git 子进程执行结果
    result = subprocess.run(
        ["git", *args],                 # 拼接成 ["git", 子命令, ...]
        cwd=settings.workspace_root,    # 在 workspace_root 内执行
        capture_output=True,            # 捕获输出
        text=True,                      # 文本解码
        timeout=30,                     # 30 秒超时
    )
    # out：合并 stdout 与 stderr
    out = (result.stdout or "") + (result.stderr or "")
    # 返回去除首尾空白的结果，空则提示无输出
    return out.strip() or "(无输出)"


@tool
def git_status() -> str:
    """Show the git working tree status, including current branch and short status."""
    # 执行 git status --short --branch（短格式 + 分支信息）
    return _git(["status", "--short", "--branch"])


@tool
def git_diff() -> str:
    """Show uncommitted changes as a unified git diff."""
    # 执行 git diff 查看未暂存的改动
    return _git(["diff"])


@tool
def git_branch() -> str:
    """List all local and remote branches."""
    # 执行 git branch -a 列出本地与远程分支
    return _git(["branch", "-a"])


@tool
def git_commit(message: str) -> str:
    """Commit all staged changes with the given commit message."""
    # 执行 git commit -m <message> 提交已暂存变更
    return _git(["commit", "-m", message])
