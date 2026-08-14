"""应用主入口模块。

启动方式：
    coding-agent            （pip install -e . 后注册的命令）
    python -m coding_agent  （直接以模块方式运行）
"""

# run：CLI 交互循环的启动函数
from coding_agent.cli.main import run


def main() -> None:
    """CLI 主入口函数（由 pyproject 的 [project.scripts] 指向此函数）。"""
    # 启动交互式 REPL
    run()


# 直接运行本文件时的入口（python -m coding_agent）
if __name__ == "__main__":
    # 调用主入口
    main()
