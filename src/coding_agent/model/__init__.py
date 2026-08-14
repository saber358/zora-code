"""模型包：负责创建与管理大模型实例。

P0 阶段：从全局配置 settings 构造 OpenAI 兼容模型。
P4 阶段：将扩展为多供应商工厂 + 模型路由 + fallback 重试。
"""

# 导出模型单例与工厂函数，供 agent 等模块使用
from coding_agent.model.base_model import create_model, model

# __all__：显式声明公开符号
__all__ = ["create_model", "model"]
