
from langchain.agents import create_agent
from agent_core.model.base_model import model


def create_react_agent():
    """返回一个 Runnable agent,调用时才真正初始化。"""
    return create_agent(model=model)






if __name__ == '__main__':
    agent = create_react_agent()
    for chunk, _ in agent.stream(
        {"messages": [{"role": "user", "content": "请介绍一下java"}]},
        stream_mode="messages",
    ):
        print(chunk.content, end="", flush=True)