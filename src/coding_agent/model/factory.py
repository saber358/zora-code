"""模型工厂模块：创建统一的聊天模型实例（OpenAI 兼容协议）。

配置来源：coding_agent.config.settings（ZORA_* 环境变量 / ~/.zora/config.toml）。
"""

# init_chat_model：LangChain 提供的统一模型构造函数（按协议 + 模型名创建实例）
from langchain.chat_models import init_chat_model

# settings：全局配置单例，提供模型名、base_url、api_key 等参数
from coding_agent.config.settings import settings


def create_model():
    """创建并返回一个 OpenAI 兼容协议的聊天模型实例。

    未配置 API 密钥时打印友好提示并退出（避免 openai 库抛晦涩 traceback）。

    返回：
        BaseChatModel：可被 LangChain Agent 直接使用的聊天模型对象。
    """
    # 检查 API 密钥：未配置时友好提示（新用户首次安装的必经场景）
    if not settings.model_api_key:
        print(
            "⚠ 未配置 API 密钥，无法启动。请任选其一：\n"
            f"  1. 编辑 {settings.zora_home / 'config.toml'}，填写 [model] 下的 api_key\n"
            "  2. 设置环境变量 ZORA_API_KEY（如 set ZORA_API_KEY=sk-xxx）\n"
            "  3. （过渡兼容）项目根 .env 的 OPENAI_API_KEY",
        )
        # SystemExit：静默退出（不打印堆栈），退出码 1
        raise SystemExit(1)
    # init_chat_model 按以下参数构造模型：
    #   model           —— 模型 ID（默认 gpt-5.5，可用 ZORA_MODEL 覆盖）
    #   model_provider  —— 协议类型，'openai' 表示 OpenAI 兼容（第三方网关同样适用）
    #   base_url        —— 第三方 API 网关地址（None 时由底层客户端回退到环境变量）
    #   api_key         —— API 密钥（None 时由底层客户端回退到环境变量）
    return init_chat_model(
        model=settings.model_name,          # 模型 ID
        model_provider=settings.model_provider,  # 协议类型（openai）
        base_url=settings.model_base_url,   # 第三方网关地址
        api_key=settings.model_api_key,     # 密钥
    )


# model：模块级单例模型对象（导入即构造一次，供各处复用，避免重复创建连接）
model = create_model()
