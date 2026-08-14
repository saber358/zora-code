"""工具注册表：统一收集工具并附加风险/审批元数据。

设计目的：
    每个工具除 LangChain 自带的 name/description/schema 外，
    额外声明 risk_level（风险等级）与 requires_approval（是否需人工审批）。
    P2 阶段的安全层将读取这些元数据，在工具执行前做权限判定与 HITL 审批。
"""

# dataclass：声明轻量数据类（ToolSpec）
from dataclasses import dataclass

# BaseTool：LangChain 工具基类（类型标注用）
from langchain_core.tools import BaseTool

# 导入四类工具模块（作为注册来源）
from coding_agent.tools import filesystem, search, shell, git


@dataclass
class ToolSpec:
    """单个工具的注册元数据。"""
    # tool：实际的 LangChain 工具对象（可被模型调用）
    tool: BaseTool
    # risk_level：风险等级（low / medium / high）
    risk_level: str
    # requires_approval：执行前是否需要人工审批（P2 生效）
    requires_approval: bool


class ToolRegistry:
    """工具注册表：按工具名维护 ToolSpec。"""

    def __init__(self) -> None:
        # self._specs：工具名 → ToolSpec 的映射字典
        self._specs: dict[str, ToolSpec] = {}

    def register(
        self,
        tool: BaseTool,
        risk_level: str = "medium",
        requires_approval: bool = False,
    ) -> None:
        """注册一个工具及其元数据。

        参数：
            tool              : 待注册的工具对象
            risk_level        : 风险等级，默认 medium
            requires_approval : 是否需审批，默认 False
        """
        # 以工具名为 key 写入注册表
        self._specs[tool.name] = ToolSpec(
            tool=tool,                          # 工具对象
            risk_level=risk_level,              # 风险等级
            requires_approval=requires_approval,  # 是否需审批
        )

    def tools(self) -> list[BaseTool]:
        """返回注册表中全部工具对象的列表（供模型绑定）。"""
        # 取出每个 ToolSpec 的 tool 字段，组成列表
        return [spec.tool for spec in self._specs.values()]

    def spec(self, name: str) -> ToolSpec | None:
        """按工具名查询元数据，不存在返回 None。"""
        # 从映射中取（不存在返回 None）
        return self._specs.get(name)


# default_registry：模块级全局默认注册表单例（P2 安全层据此查询元数据）
default_registry = ToolRegistry()


def build_default_tools() -> list[BaseTool]:
    """注册 P1 全部默认工具，并返回工具对象列表。

    返回：
        list[BaseTool] —— 供模型 bind_tools 使用的工具列表。
    """
    # ---- 文件系统工具 ----
    default_registry.register(filesystem.read_file, risk_level="low")                       # 读文件：低风险
    default_registry.register(filesystem.list_dir, risk_level="low")                        # 列目录：低风险
    default_registry.register(filesystem.write_file, risk_level="medium", requires_approval=True)  # 写文件：中风险+审批
    default_registry.register(filesystem.edit_file, risk_level="medium", requires_approval=True)  # 编辑文件：中风险+审批

    # ---- 检索工具 ----
    default_registry.register(search.grep, risk_level="low")   # 正则搜索：低风险
    default_registry.register(search.glob, risk_level="low")   # 文件名匹配：低风险

    # ---- Shell 工具 ----
    default_registry.register(shell.run_shell, risk_level="high", requires_approval=True)   # 执行命令：高风险+审批

    # ---- Git 工具 ----
    default_registry.register(git.git_status, risk_level="low")                              # 查看状态：低风险
    default_registry.register(git.git_diff, risk_level="low")                                # 查看差异：低风险
    default_registry.register(git.git_branch, risk_level="low")                              # 查看分支：低风险
    default_registry.register(git.git_commit, risk_level="high", requires_approval=True)     # 提交：高风险+审批

    # 返回全部工具对象
    return default_registry.tools()
