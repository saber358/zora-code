"""配置包：集中管理应用全部配置项。

对外暴露：
    Settings : 配置类（类型安全、可校验）
    settings : 全局单例配置对象（导入即加载）
"""

# 从 settings 子模块导入两个符号，供外部 from coding_agent.config import settings 使用
from coding_agent.config.settings import Settings, settings

# __all__：显式声明本包对外公开的符号（from coding_agent.config import * 时生效）
__all__ = ["Settings", "settings"]
