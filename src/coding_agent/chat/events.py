"""事件模型：chat 层向上层（CLI）产出的结构化流式事件。

设计目的：
    屏蔽底层 astream_events 的复杂事件形态，只向上暴露四种语义清晰的事件：
        TextEvent         —— AI 回答的文本片段
        ToolPendingEvent  —— 模型已决定调用工具（仅知工具名，参数未生成完）
        ToolStartEvent    —— 工具调用开始（含工具名与参数）
        ToolEndEvent      —— 工具调用结束（含工具名与完整结果）
"""

# dataclass：声明轻量数据类
from dataclasses import dataclass


@dataclass
class TextEvent:
    """AI 回答的文本片段（流式 token）。"""
    # content：本片段文本内容
    content: str


@dataclass
class ToolPendingEvent:
    """模型已决定调用工具（参数尚未生成完全，仅知工具名）。"""
    # name：工具名（如 read_file / grep）
    name: str


@dataclass
class ToolStartEvent:
    """工具调用开始事件。"""
    # name：工具名（如 read_file / grep）
    name: str
    # args：工具参数字典（如 {"path": "README.md"}）
    args: dict


@dataclass
class ToolEndEvent:
    """工具调用结束事件。"""
    # name：工具名
    name: str
    # output：工具返回的完整文本结果（供生成摘要，不直接展示）
    output: str
