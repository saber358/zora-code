"""ReAct Agent 模块：创建无状态的 ReAct 推理-行动 Agent。

P0 说明：保留原有 create_agent 实现，保证现状可运行。
P1 说明：将替换为 LangGraph 状态机（计划-执行-HITL），本文件保留为兼容入口。
"""

# create_agent：LangChain 提供的高层 Agent 工厂（内部封装 ReAct 循环与工具绑定）
from langchain.agents import create_agent

# model：全局模型单例（来自模型工厂）
from coding_agent.model.base_model import model


def create_react_agent():
    """返回一个 Runnable Agent（惰性初始化，调用 stream/invoke 时才真正执行）。

    返回：
        Runnable —— 可调用 .stream(...) / .invoke(...) 的 Agent 对象。
    """
    # create_agent(model=model)：以指定模型创建 Agent
    # 注意：当前未绑定任何工具（tools 参数缺省），P1 阶段会通过工具注册表绑定
    return create_agent(model=model)


# 直接运行本文件时的自测入口（python -m coding_agent.agents.react_agent）
if __name__ == "__main__":
    # 构造一个 Agent 实例
    agent = create_react_agent()
    # agent.stream：流式运行，输入问题"请介绍一下java"
    # 迭代产出 (chunk, _) 元组，chunk.content 为文本片段
    for chunk, _ in agent.stream(
        {"messages": [{"role": "user", "content": "请介绍一下java"}]},  # 输入消息
        stream_mode="messages",  # 消息级流式
    ):
        # 逐片段打印文本内容，end="" 不换行，flush=True 立即刷新到终端
        print(chunk.content, end="", flush=True)
