"""配置包：Zora 用户配置（~/.zora/config.toml）与全局设置。

对外暴露：
    Settings         : 配置类（类型安全）
    settings         : 全局配置单例（导入即完成三层加载）
    get_zora_home    : 配置目录路径（默认 ~/.zora）
    get_config_path  : 配置文件路径（~/.zora/config.toml）
"""

# 导出路径工具
from coding_agent.config.paths import get_config_path, get_zora_home
# 导出配置类与单例
from coding_agent.config.settings import Settings, settings

# __all__：显式声明公开符号
__all__ = ["Settings", "settings", "get_zora_home", "get_config_path"]
