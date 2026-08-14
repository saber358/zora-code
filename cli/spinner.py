"""终端"思考中"动画:在模型输出前显示动态 spinner。

用法:
    spinner = ThinkingSpinner().start()
    try:
        ... 流式读取 ...
    finally:
        spinner.stop()
"""

import itertools
import threading
import time
import unicodedata

# 旋转字符;若终端显示异常可换回 ASCII: "|/-\\"
_FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

_HIDE_CURSOR = "\x1b[?25l"  # 隐藏文本光标
_SHOW_CURSOR = "\x1b[?25h"  # 恢复文本光标


def _display_width(text: str) -> int:
    """终端显示宽度:CJK 等宽字符按 2 列计,用于精确清行。"""
    return sum(
        2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        for ch in text
    )


class ThinkingSpinner:
    """后台线程旋转 spinner,stop() 时清除所在行并恢复光标(可重复调用)。"""

    def __init__(self, message: str = "思考中"):
        self._message = message
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopped = False

    def start(self) -> "ThinkingSpinner":
        if self._thread is not None:
            return self
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def _run(self) -> None:
        # 隐藏文本光标,避免动画文字后面跟着一个黑色光标块
        print(_HIDE_CURSOR, end="", flush=True)
        try:
            for frame in itertools.cycle(_FRAMES):
                if self._stop_event.is_set():
                    break
                # \r 回到行首原地刷新,避免终端滚动
                print(f"\r{frame} {self._message}...", end="", flush=True)
                time.sleep(0.1)
        finally:
            pass

    def stop(self) -> None:
        """停掉动画,按显示宽度覆盖所在行,恢复光标(幂等)。"""
        if self._stopped:
            return
        self._stopped = True
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=0.5)
            self._thread = None
        # 帧字符(1)+空格(1)+消息宽度+省略号(3)
        width = 2 + _display_width(self._message) + 3
        print(f"\r{' ' * width}\r{_SHOW_CURSOR}", end="", flush=True)
