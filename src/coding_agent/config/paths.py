"""Zora 配置目录管理模块。

目录约定（对齐 Codex 的 ~/.codex 布局）：
    ~/.zora/            —— Zora 用户配置目录（可用 ZORA_HOME 环境变量覆盖）
    ~/.zora/config.toml —— 用户配置文件（base_url / api_key / model 等）
    未来扩展：sessions/（会话）、logs/（日志）等
"""

# os：读取环境变量（ZORA_HOME）
import os

# Path：路径对象
from pathlib import Path


def get_zora_home() -> Path:
    """返回 Zora 配置目录路径。

    优先级：环境变量 ZORA_HOME → 用户主目录下的 .zora。

    返回：
        Path —— 配置目录绝对路径。
    """
    # 读 ZORA_HOME；未设置则回退 ~/.zora（Path.home() 为当前用户主目录）
    return Path(os.getenv("ZORA_HOME") or (Path.home() / ".zora"))


def get_config_path() -> Path:
    """返回用户配置文件路径（~/.zora/config.toml）。"""
    # 配置目录 + 文件名
    return get_zora_home() / "config.toml"


def ensure_zora_dir() -> Path:
    """确保 Zora 配置目录存在（不存在则创建），返回目录路径。"""
    # 取配置目录
    home = get_zora_home()
    # 递归创建（exist_ok=True：已存在不报错）
    home.mkdir(parents=True, exist_ok=True)
    # 返回目录路径
    return home
