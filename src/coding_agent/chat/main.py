"""对话入口模块：把用户输入交给 Agent，返回稳定的流式协议。

流式协议说明：
    chat_with_ai 返回一个迭代器，每项为 (message_chunk, metadata) 元组。
    CLI 层消费该协议做实时打印与渲染。
"""

# create_react_agent：从 agent 模块导入的 Agent 构造工厂
from coding_agent.agents.react_agent import create_react_agent


def chat_with_ai(user_input):
    """以流式方式与 AI 对话。

    参数：
        user_input : str —— 用户输入的自然语言消息

    返回：
        iterator —— 迭代器，每项为 (message_chunk, metadata) 元组；
                    message_chunk 含 .content 属性，metadata 含流式元信息。
    """
    # 每次调用都新构造一个 Agent（当前为无状态 Agent，P1 引入会话持久化后会改为复用/恢复）
    agent = create_react_agent()
    # agent.stream：以指定流式模式运行 Agent
    #   输入：{"messages": [用户消息]}，消息角色为 "user"
    #   stream_mode="messages"：逐消息块产出 (chunk, metadata) 元组
    return agent.stream(
        {"messages": [{"role": "user", "content": user_input}]},  # 构造输入消息列表
        stream_mode="messages",  # 指定消息级流式模式
    )
