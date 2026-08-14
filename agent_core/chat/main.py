from agent_core.agents.react_agent import create_react_agent



def chat_with_ai(user_input):
    """返回稳定流式协议的消息块迭代器,每项为 (message_chunk, metadata)。"""
    agent = create_react_agent()
    return agent.stream(
        {"messages": [{"role": "user", "content": user_input}]},
        stream_mode="messages",
    )
