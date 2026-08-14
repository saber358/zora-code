"""工具包：Coding Agent 可调用的工具集合。

P0 阶段：仅保留示例天气工具（get_weather）。
P1 阶段：新增 filesystem / search / shell / git 四类工具，并通过 registry 统一注册。
"""

# 导出示例天气工具（当前未绑定到 Agent，仅作工具编写范式参考）
from coding_agent.tools.weather import get_weather

# __all__：显式声明公开符号
__all__ = ["get_weather"]
