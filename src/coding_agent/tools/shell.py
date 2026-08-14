"""Shell 工具：在工作区内执行受限命令。

安全说明（P1）：
    当前为"最小可行"实现——限定工作目录 + 超时 + 输出捕获。
P2 将升级为沙箱：命令白名单、资源限制（CPU/内存）、危险命令（rm -rf / sudo / curl|sh）拦截。
"""

# subprocess：创建子进程执行命令
import subprocess

# tool：LangChain 工具装饰器
from langchain_core.tools import tool

# settings：全局配置单例（提供 workspace_root）
from coding_agent.config.settings import settings


@tool
def run_shell(command: str, timeout: int = 30) -> str:
    """Run a shell command inside the workspace. Returns combined stdout and stderr."""
    try:
        # result：子进程执行结果对象
        #   command      —— 待执行的命令字符串
        #   shell=True   —— 通过系统 shell 解析（Windows 为 cmd；P2 将改为白名单校验）
        #   cwd          —— 工作目录固定为 workspace_root（限制作用范围）
        #   capture_output —— 捕获 stdout/stderr（text=True 时按文本返回）
        #   timeout      —— 超时秒数，超时会抛 TimeoutExpired
        result = subprocess.run(
            command,                      # 命令字符串
            shell=True,                   # 走系统 shell
            cwd=settings.workspace_root,  # 限定工作目录
            capture_output=True,          # 捕获输出
            text=True,                    # 输出解码为文本
            timeout=timeout,              # 超时限制
        )
    except subprocess.TimeoutExpired:
        # 超时：返回友好错误，不抛出异常打断 Agent
        return f"错误：命令执行超时（>{timeout} 秒）"
    # out：合并 stdout 与 stderr（先 stdout 后 stderr）
    out = (result.stdout or "") + (result.stderr or "")
    # 有输出则返回，否则返回退出码提示
    return out if out.strip() else f"(退出码 {result.returncode}，无输出)"
