"""配置模块：三层配置加载与全局设置单例。

配置优先级（高 → 低）：
    1. 环境变量 ZORA_*（如 ZORA_API_KEY）
    2. 用户配置文件 ~/.zora/config.toml（首次运行自动生成模板）
    3. 旧版 OPENAI_* 环境变量（过渡兼容，来自项目根 .env）
    4. 代码默认值

当前仅支持 OpenAI 格式的模型协议（provider = "openai"）。
"""

# os：读取环境变量（ZORA_* / OPENAI_*）
import os

# tomllib：解析 TOML 配置文件（Python 3.11+ 内置，无需额外依赖）
import tomllib

# Path：路径类型
from pathlib import Path

# load_dotenv：加载项目根 .env（兼容旧版 OPENAI_* 配置；override=False 不覆盖已有环境变量）
from dotenv import load_dotenv

# BaseModel：pydantic 数据模型（类型安全）
from pydantic import BaseModel

# 路径工具：配置目录与配置文件路径
from coding_agent.config.paths import ensure_zora_dir, get_config_path, get_zora_home

# 模块导入时加载项目根 .env（旧版 OPENAI_* 兼容层）
load_dotenv(override=False)


# _CONFIG_TEMPLATE：首次运行时写入 ~/.zora/config.toml 的模板（带注释说明）
_CONFIG_TEMPLATE = """# ============================================================
# Zora Code 用户配置文件（首次运行自动生成，可手动编辑）
#
# 配置优先级（高 → 低）：
#   1. 环境变量 ZORA_*（如 ZORA_API_KEY）
#   2. 本文件
#   3. 旧版 OPENAI_* 环境变量（过渡兼容）
#   4. 代码默认值
#
# 修改后重启 Zora 生效。
# ============================================================

[model]
# 模型协议类型：目前仅支持 openai 格式
provider = "openai"
# 第三方 OpenAI 兼容 API 地址（如 https://api.example.com/v1）
base_url = ""
# API 密钥（建议用环境变量 ZORA_API_KEY 提供，不写入本文件更安全）
api_key = ""
# 模型 ID（按第三方提供的模型名填写；留空则使用默认 gpt-5.5）
model = ""
"""


class Settings(BaseModel):
    """应用全局配置（类型安全，字段含义见各注释）。"""

    # ---- 模型配置（目前仅支持 openai 格式）----

    # model_provider：模型协议类型，固定 openai（第三方 OpenAI 兼容网关同样适用）
    model_provider: str = "openai"
    # model_base_url：第三方 OpenAI 兼容 API 地址（如 https://api.example.com/v1）
    model_base_url: str | None = None
    # model_api_key：API 密钥（绝不允许写入日志/审计）
    model_api_key: str | None = None
    # model_name：模型 ID（按第三方提供的模型名填写）
    model_name: str = "gpt-5.5"

    # ---- 路径与行为配置 ----

    # zora_home：Zora 配置目录（默认 ~/.zora，可用 ZORA_HOME 覆盖）
    zora_home: Path = Path.home() / ".zora"
    # workspace_root：Agent 可操作文件的工作区根目录（沙箱边界，越界拒绝）
    workspace_root: Path = Path.cwd()
    # max_iterations：单次任务最多调用工具的轮数（预留：成本控制）
    max_iterations: int = 10
    # recursion_limit：LangGraph 状态机最大递归步数（agent⇄tools 循环上限）
    recursion_limit: int = 100


def ensure_config_file() -> None:
    """确保配置文件存在：首次运行时生成带注释的模板。"""
    # 确保配置目录存在（~/.zora）
    ensure_zora_dir()
    # 配置文件路径
    path = get_config_path()
    # 已存在则跳过（不覆盖用户配置）
    if path.exists():
        return
    # 写入模板
    path.write_text(_CONFIG_TEMPLATE, encoding="utf-8")
    # 提示用户填写
    print(f"已生成配置文件：{path}（请填写 [model] 下的 base_url / api_key / model）")


def _read_user_config() -> dict:
    """读取用户配置文件内容（不存在或解析失败返回空字典）。"""
    # 配置文件路径
    path = get_config_path()
    # 不存在返回空字典
    if not path.exists():
        return {}
    # 尝试解析 TOML；失败时不阻断启动，提示后返回空字典
    try:
        with open(path, "rb") as f:  # tomllib 要求二进制模式
            return tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError) as e:
        # 配置损坏：给出明确提示（工程化要求：单点配置错误不致命）
        print(f"⚠ 配置文件解析失败，已忽略：{path}（{e}）")
        return {}


def load_settings() -> Settings:
    """按优先级加载配置并返回 Settings 实例。

    加载顺序（高 → 低）：
        ZORA_* 环境变量 → config.toml → OPENAI_* 旧环境变量 → 默认值
    """
    # 确保配置文件存在（首次运行生成模板）
    ensure_config_file()
    # 读取用户配置
    cfg = _read_user_config()
    # model_cfg：TOML 中 [model] 表的内容（异常结构回退空字典）
    model_cfg = cfg.get("model", {}) if isinstance(cfg, dict) else {}

    def pick(env_name: str, toml_key: str, fallback: str | None):
        """按优先级取值：ZORA_* 环境变量 → config.toml → fallback。

        参数：
            env_name : 新环境变量名（如 ZORA_API_KEY）
            toml_key : config.toml 中 [model] 表的键（如 api_key）
            fallback : 兜底值（旧 OPENAI_* 环境变量或硬编码默认值）

        返回：
            str | None —— 最终取值。
        """
        # 1. ZORA_* 环境变量（非空才采用）
        val = os.getenv(env_name)
        if val:
            return val
        # 2. config.toml 的 [model] 表（非空才采用）
        val = model_cfg.get(toml_key)
        if val not in (None, ""):
            return val
        # 3. 兜底值
        return fallback

    # 构造 Settings（旧版 OPENAI_* 环境变量作为 fallback 兼容）
    return Settings(
        model_provider=pick("ZORA_PROVIDER", "provider", "openai"),
        model_base_url=pick("ZORA_BASE_URL", "base_url", os.getenv("OPENAI_BASE_URL")),
        model_api_key=pick("ZORA_API_KEY", "api_key", os.getenv("OPENAI_API_KEY")),
        model_name=pick("ZORA_MODEL", "model", os.getenv("OPENAI_MODEL") or "gpt-5.5"),
        zora_home=get_zora_home(),
    )


# settings：模块级全局配置单例（导入本模块时即完成加载）
settings = load_settings()
