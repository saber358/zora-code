"""终端动画模块：显示"思考中"或"工具执行中"的动态 spinner。

用法：
    spinner = ThinkingSpinner("思考中...").start()   # 开始动画
    spinner.set_message("Read(README.md)")           # 动态更换文案（可选）
    spinner.stop()                                   # 停止并清行
    # 或工具完成时定格为绿点：
    spinner.stop_with_dot()                          # ● 工具名 定格 + 换行
"""

# itertools.cycle：无限循环迭代某个序列（用于循环播放旋转字符帧）
import itertools
# threading.Event / Thread：用后台线程驱动动画，用事件控制停止
import threading
# time.sleep：控制动画刷新间隔
import time
# unicodedata：计算字符的终端显示宽度（区分 CJK 宽字符）
import unicodedata

# _FRAMES：旋转字符序列（盲文点阵）；若终端显示异常可换 ASCII： "|/-\\"
_FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

# _HIDE_CURSOR：ANSI 转义序列，隐藏文本光标（避免动画后跟着光标块）
_HIDE_CURSOR = "\x1b[?25l"
# _SHOW_CURSOR：ANSI 转义序列，恢复显示文本光标
_SHOW_CURSOR = "\x1b[?25h"

# _GREEN：ANSI 绿色前景色起始序列
_GREEN = "\x1b[32m"
# _RESET：ANSI 颜色重置序列
_RESET = "\x1b[0m"
# _GREEN_DOT：绿点 ●（带颜色包裹，用于工具成功状态）
_GREEN_DOT = f"{_GREEN}●{_RESET}"


def _display_width(text: str) -> int:
    """计算文本的终端显示宽度（CJK 等宽字符按 2 列计），用于精确清行。

    参数：
        text : str —— 待计算的文本

    返回：
        int —— 文本在终端所占列数。
    """
    # 对每个字符：若属于全角/宽字符（W=宽，F=全角）则计 2 列，否则计 1 列，最后求和
    return sum(
        2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1  # 宽字符计 2，普通计 1
        for ch in text
    )


class ThinkingSpinner:
    """后台线程驱动的 spinner：start() 启动，stop() 清行，stop_with_dot() 绿点定格。"""

    def __init__(self, message: str = "思考中..."):
        # self._message：spinner 旁显示的文本（可被 set_message 动态更新）
        self._message = message
        # self._stop_event：线程停止事件（set 后动画循环退出）
        self._stop_event = threading.Event()
        # self._thread：后台动画线程句柄（未启动时为 None）
        self._thread: threading.Thread | None = None
        # self._stopped：是否已停止（保证 stop 幂等）
        self._stopped = False

    def set_message(self, message: str) -> None:
        """动态更新动画显示的文本（线程循环中读取，实时生效）。

        参数：
            message : str —— 新的显示文本
        """
        # 直接赋值（字符串赋值是原子操作，线程安全）
        self._message = message

    @property
    def message(self) -> str:
        """当前显示文本（只读，供外部判断 spinner 所处状态）。"""
        # 返回当前文案
        return self._message

    def start(self) -> "ThinkingSpinner":
        """启动动画线程并返回自身（支持链式调用）。

        返回：
            ThinkingSpinner —— 自身实例。
        """
        # 若线程已存在（已启动过）则直接返回，避免重复启动
        if self._thread is not None:
            return self
        # 创建守护线程，目标函数为 self._run；daemon=True 使主程序退出时自动结束
        self._thread = threading.Thread(target=self._run, daemon=True)
        # 启动线程（开始循环播放动画）
        self._thread.start()
        # 返回自身
        return self

    def _run(self) -> None:
        """动画线程主循环：隐藏光标后循环打印旋转帧，直到被 stop。"""
        # 先隐藏文本光标（不换行，立即刷新）
        print(_HIDE_CURSOR, end="", flush=True)
        try:
            # itertools.cycle 无限循环旋转字符序列，每次取下一帧
            for frame in itertools.cycle(_FRAMES):
                # 若 stop 事件已触发则退出循环
                if self._stop_event.is_set():
                    break
                # \r 回到行首原地刷新；打印"帧字符 + 空格 + 当前文案"
                print(f"\r{frame} {self._message}", end="", flush=True)
                # 休眠 0.1 秒控制刷新频率（避免刷屏）
                time.sleep(0.1)
        finally:
            # 保留位：退出时的清理（光标恢复统一在 stop 方法中处理）
            pass

    def stop(self) -> None:
        """停止动画，按显示宽度清空所在行并恢复光标（幂等，可重复调用）。"""
        # 若已停止则直接返回（幂等保证）
        if self._stopped:
            return
        # 标记为已停止
        self._stopped = True
        # 触发停止事件，让动画循环退出
        self._stop_event.set()
        # 若线程存在则等待其结束（最多 0.5 秒），然后清空句柄
        if self._thread is not None:
            self._thread.join(timeout=0.5)
            self._thread = None
        # 计算需清除的列宽：帧字符(1) + 空格(1) + 文案宽度
        width = 2 + _display_width(self._message)
        # \r 回到行首，用等宽空格覆盖动画内容，再回到行首，恢复光标
        print(f"\r{' ' * width}\r{_SHOW_CURSOR}", end="", flush=True)

    def stop_with_dot(self) -> None:
        """停止动画，用绿点替换帧定格当前行并换行（工具完成状态，幂等）。"""
        # 若已停止则直接返回（幂等保证）
        if self._stopped:
            return
        # 标记为已停止
        self._stopped = True
        # 触发停止事件，让动画循环退出
        self._stop_event.set()
        # 若线程存在则等待其结束（最多 0.5 秒），然后清空句柄
        if self._thread is not None:
            self._thread.join(timeout=0.5)
            self._thread = None
        # \r 回到行首，用绿点替换动画帧，打印"● 文案"并恢复光标
        print(f"\r{_GREEN_DOT} {self._message}{_SHOW_CURSOR}", end="", flush=True)
        # 换行：工具状态行定格，后续摘要另起一行
        print()
