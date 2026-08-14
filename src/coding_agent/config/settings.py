"""配置模块：使用 pydantic-settings 定义类型安全的分层配置。

配置优先级（后者覆盖前者）：
    1. 代码中的默认值（字段的 default 值）
    2. .env 文件中的值
    3. 操作系统环境变量中的值

P3 阶段会扩展为完整分层：系统默认 → 组织 → 项目 → 用户 → 环境变量。
"""

# 从标准库导入 Path 类型，用于表示文件系统路径
from pathlib import Path

# Field：用于给字段附加元数据（如环境变量别名、默认值等）
from pydantic import Field

# BaseSettings：pydantic-settings 的基类，能自动从 .env 和环境变量加载配置
# SettingsConfigDict：配置加载行为的字典（env 文件路径、编码等）
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用全局配置类。

    所有配置项集中在此声明，类型安全：错误的类型会在启动时立即报错。
    每个字段都有默认值，可被 .env 或环境变量覆盖。
    """

    # ---- 模型相关配置（D1 已确认：第三方 OpenAI 兼容 API）----

    # model_provider：模型协议类型，固定 'openai' 表示 OpenAI 兼容协议（第三方网关也走这个）
    model_provider: str = "openai"

    # model_name：模型 ID，默认 'gpt-5.5'；validation_alias 指定从环境变量 OPENAI_MODEL 读取
    model_name: str = Field(default="gpt-5.5", validation_alias="OPENAI_MODEL")

    # openai_base_url：第三方 API 网关地址（如 https://xxx/v1），从 OPENAI_BASE_URL 读取
    openai_base_url: str | None = Field(default=None, validation_alias="OPENAI_BASE_URL")

    # openai_api_key：API 密钥，从 OPENAI_API_KEY 读取；此值绝不允许写入日志或审计
    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")

    # ---- 路径相关配置 ----

    # workspace_root：Agent 可操作文件/命令的工作区根目录（沙箱边界，越界一律拒绝）
    workspace_root: Path = Path.cwd()

    # ---- Agent 行为配置 ----

    # max_iterations：单次任务中 Agent 最多调用工具的次数（防止死循环、控制成本）
    max_iterations: int = 10

    # recursion_limit：LangGraph 状态机的最大递归步数（agent⇄tools 循环上限）
    # 默认 100 步（约 50 轮工具调用），复杂编码任务通常足够；可用环境变量 RECURSION_LIMIT 覆盖
    recursion_limit: int = 100

    # ---- 加载行为配置 ----

    # model_config：pydantic-settings 的加载配置字典
    model_config = SettingsConfigDict(
        env_file=".env",          # env_file：从项目根目录的 .env 加载（相对当前工作目录）
        env_file_encoding="utf-8",  # env_file_encoding：.env 文件的字符编码
        extra="ignore",           # extra：忽略 .env/环境中未声明的多余变量（不报错）
        case_sensitive=False,     # case_sensitive：环境变量名匹配不区分大小写
        populate_by_name=True,    # populate_by_name：允许用字段名（如 model_name）直接赋值
        protected_namespaces=(),  # protected_namespaces：清空保护命名空间，允许 model_name/model_provider 等以 model_ 开头的字段
    )


# settings：模块级全局单例配置对象（import 本模块时即完成加载与类型校验）
# 后续所有模块统一 from coding_agent.config import settings 复用同一个实例
settings = Settings()
