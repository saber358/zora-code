"""冒烟测试：验证关键 API 与项目模块在当前 LangChain/LangGraph 版本下可正常导入。

运行：python tests/smoke_import.py（或安装后 python -m pytest tests/）
"""

# sys：用于临时把 src 目录加入模块搜索路径（未 pip install -e . 时也能找到 coding_agent）
import sys

# 把项目 src 目录插到 sys.path 最前面（正式安装后可去掉此步）
sys.path.insert(0, "src")


def check(label: str, fn):
    """执行一次导入/调用检查，打印通过或失败。

    参数：
        label : 检查项名称
        fn    : 待执行的检查函数（无参）
    """
    # 尝试执行检查函数
    try:
        fn()
        # 成功：打印 [OK]
        print(f"[OK]   {label}")
    except Exception as e:  # 捕获任何异常
        # 失败：打印异常类型与信息
        print(f"[FAIL] {label}: {type(e).__name__}: {e}")


# ---- 1. LangChain 关键 API 检查 ----
check("langchain.chat_models.init_chat_model", lambda: __import__("langchain.chat_models", fromlist=["init_chat_model"]).init_chat_model)
check("langchain.agents.create_agent", lambda: __import__("langchain.agents", fromlist=["create_agent"]).create_agent)

# ---- 2. LangGraph 关键 API 检查 ----
check("langgraph.prebuilt.ToolNode/tools_condition", lambda: (__import__("langgraph.prebuilt", fromlist=["ToolNode", "tools_condition"])))
check("langgraph.graph.StateGraph/START/END", lambda: (__import__("langgraph.graph", fromlist=["StateGraph", "START", "END"])))
check("langgraph.graph.message.add_messages", lambda: __import__("langgraph.graph.message", fromlist=["add_messages"]).add_messages)

# ---- 3. langchain_core 关键 API 检查 ----
check("langchain_core.tools.tool/BaseTool", lambda: (__import__("langchain_core.tools", fromlist=["tool", "BaseTool"])))
check("langchain_core.messages.BaseMessage", lambda: __import__("langchain_core.messages", fromlist=["BaseMessage"]).BaseMessage)

# ---- 4. 项目模块导入检查（会触发模型构造与图编译）----
check("coding_agent.config", lambda: __import__("coding_agent.config"))
check("coding_agent.model", lambda: __import__("coding_agent.model"))
check("coding_agent.tools", lambda: __import__("coding_agent.tools"))
check("coding_agent.tools.registry", lambda: __import__("coding_agent.tools.registry"))
check("coding_agent.agent (LangGraph 编译)", lambda: __import__("coding_agent.agent"))
check("coding_agent.chat", lambda: __import__("coding_agent.chat"))
