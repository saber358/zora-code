"""工具公共基类：工作区路径解析与安全边界校验。

所有文件/检索/命令类工具都必须通过 resolve_workspace_path 解析路径，
确保 Agent 无法越出 workspace_root 操作外部文件（P2 会进一步强化符号链接等防护）。
"""

# Path：表示文件系统路径
from pathlib import Path

# settings：全局配置单例，提供 workspace_root（工作区根目录）
from coding_agent.config.settings import settings


class WorkspaceError(ValueError):
    """工作区越界异常：当请求路径越出 workspace_root 时抛出。"""
    # 空实现即可，继承 ValueError 的全部行为（仅作为语义化异常类型）
    pass


def resolve_workspace_path(path: str) -> Path:
    """把用户/模型提供的路径解析为工作区内的绝对路径，并校验不越界。

    参数：
        path : str —— 相对工作区根目录的路径（也允许传入绝对路径，但必须在根目录内）

    返回：
        Path —— 规范化后的绝对路径对象。

    异常：
        WorkspaceError —— 当解析后的路径越出 workspace_root 时抛出。
    """
    # root：工作区根目录的绝对、规范化路径（消除 ..、符号链接、盘符大小写差异）
    root = settings.workspace_root.resolve()
    # p：将传入路径拼到根目录后再规范化（若 path 为绝对路径，pathlib 会丢弃 root 前缀）
    p = (root / path).resolve()
    # 判断 p 是否仍是 root 的子路径（is_relative_to 为 Python 3.9+ 提供）
    if not p.is_relative_to(root):
        # 越界：抛出语义化异常，拒绝本次操作
        raise WorkspaceError(f"路径越界，已拒绝: {path}")
    # 返回安全路径
    return p
