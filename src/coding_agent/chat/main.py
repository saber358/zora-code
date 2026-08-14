"""对话入口模块：把用户输入交给 LangGraph Agent，返回稳定的流式协议。

流式协议说明：
    chat_with_ai 返回一个迭代器，每项为 (message_chunk, metadata) 元组。
    CLI 层消费该协议做实时打印与渲染。
"""

# agent：模块级 LangGraph 状态机单例（P1 起替代旧的 create_react_agent）
from coding_agent.agent.graph import agent
# settings：全局配置单例（提供工作区根目录）
from coding_agent.config.settings import settings


def chat_with_ai(user_input):
    """以流式方式与 AI 对话。

    参数：
        user_input : str —— 用户输入的自然语言消息

    返回：
        iterator —— 迭代器，每项为 (message_chunk, metadata) 元组；
                    message_chunk 含 .content 属性，metadata 含流式元信息。
    """
    # initial_state：状态机的初始状态（完整填充所有字段）
    initial_state = {
        "messages": [{"role": "user", "content": user_input}],  # 用户消息（角色 user）
        "mode": "chat",                     # 交互模式：chat（P1 固定）
        "workspace": str(settings.workspace_root),  # 工作区根目录字符串
        "usage": {},                        # 用量累计：空字典
        "session_id": "",                   # 会话标识：P1 暂为空
    }
    # agent.stream：以消息级流式模式运行状态机，产出 (chunk, metadata) 元组
    return agent.stream(
        initial_state,       # 初始状态
        stream_mode="messages",  # 消息级流式
    )
