"""模块入口：使 python -m coding_agent 可直接启动 CLI。

说明：python -m <包名> 会寻找包内的 __main__.py 并执行，
因此需要本文件把执行转发到 main.main()。
（若用 python -m coding_agent.main 则直接执行 main.py，本文件可省略。）
"""

# main：CLI 主入口函数（来自 coding_agent.main 模块）
from coding_agent.main import main


# 仅当以 python -m coding_agent 方式直接运行时，__name__ 才等于 "__main__"
if __name__ == "__main__":
    # 启动交互式 REPL
    main()
