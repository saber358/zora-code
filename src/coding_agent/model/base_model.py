"""模型工厂模块：创建统一的聊天模型实例。

迁移说明：原 agent_core/model/base_model.py 直接写死 provider/model，
且依赖 dotenv 手动加载 .env。现改为：
    - 配置来源统一走 coding_agent.config.settings（pydantic-settings）
    - 模型参数（model/base_url/api_key）从 settings 读取，可被环境变量覆盖
"""

# init_chat_model：LangChain 提供的统一模型构造函数（按协议 + 模型名创建实例）
from langchain.chat_models import init_chat_model

# settings：全局配置单例，提供模型名、base_url、api_key 等参数
from coding_agent.config.settings import settings


def create_model():
    """创建并返回一个 OpenAI 兼容协议的聊天模型实例。

    返回：
        BaseChatModel：可被 LangChain Agent 直接使用的聊天模型对象。
    """
    # init_chat_model 按以下参数构造模型：
    #   model           —— 模型 ID（默认 gpt-5.5，可用 OPENAI_MODEL 覆盖）
    #   model_provider  —— 协议类型，'openai' 表示 OpenAI 兼容（第三方网关同样适用）
    #   base_url        —— 第三方 API 网关地址（None 时由底层客户端回退到环境变量）
    #   api_key         —— API 密钥（None 时由底层客户端回退到环境变量）
    return init_chat_model(
        model=settings.model_name,          # 模型 ID
        model_provider=settings.model_provider,  # 协议类型（openai）
        base_url=settings.openai_base_url,  # 网关地址
        api_key=settings.openai_api_key,    # 密钥
    )


# model：模块级单例模型对象（导入即构造一次，供各处复用，避免重复创建连接）
model = create_model()
