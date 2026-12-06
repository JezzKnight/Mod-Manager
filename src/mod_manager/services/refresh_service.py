"""切换 MOD 之后触发 3DMigoto 重新加载（等价于在游戏里按刷新键）。

背景
----
MOD Manager 通过给文件夹加 / 去 ``DISABLED `` 前缀来启用禁用 MOD，而 3DMigoto 的
``d3dx.ini`` 里有一行 ``exclude_recursive = DISABLED*`` —— 因此改动文件夹名之后，
必须让它重新扫描一次配置（游戏内默认按 F10，即 ``reload_config``）才会生效。

为什么不能"直接注入一个按键就完事"
----------------------------------
3DMigoto 只在**前台窗口属于游戏进程**时才处理按键 —— 它 ``input.cpp`` 里的判定是::

    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    return (pid == GetCurrentProcessId());

而本程序通常才是前台窗口，尤其是你开了置顶、一边看游戏一边点按钮的时候。
所以刷新必须挑"游戏已经在前台"的时机发送，否则按键会被直接忽略。

两级触发
--------
- **切回游戏时刷新**（``on_focus``，默认开）：只登记一个待刷新标记，之后每次
  ``poll()`` 检查前台窗口，一旦游戏成为前台就立刻补发按键。不抢焦点、零打扰。
- **立即刷新**（``immediate``，默认关）：登记后马上把游戏窗口切到前台、发键、
  再把前台还给本程序。用于"一直不切回游戏"的场景（例如用手柄玩），代价是焦点会
  短暂闪一下。
"""

from __future__ import annotations

import time

from ..config.constants import DEFAULT_REFRESH_VK, GAME_PROCESSES
from ..utils import winapi


class RefreshService:
    """登记 / 发送 3DMigoto 的重载按键。全部方法都在调用线程内同步完成。"""

    def __init__(self, process_map: dict[str, tuple[str, ...]] | None = None) -> None:
        self._process_map: dict[str, tuple[str, ...]] = dict(process_map or GAME_PROCESSES)
        self._pending: set[str] = set()   # 待刷新游戏的进程名（小写）
        self._enabled = False
        self._on_focus = True
        self._immediate = False
        self._hotkey_vk = DEFAULT_REFRESH_VK
        self._owner_hwnd = 0              # 本程序主窗口，"立即刷新"后把前台还给它

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def configure(
        self,
        *,
        enabled: bool,
        on_focus: bool,
        immediate: bool,
        hotkey_vk: int,
    ) -> None:
        self._enabled = bool(enabled)
        self._on_focus = bool(on_focus)
        self._immediate = bool(immediate)
        self._hotkey_vk = int(hotkey_vk) if 0 < int(hotkey_vk) < 256 else DEFAULT_REFRESH_VK
        if not self._enabled:
            self._pending.clear()

    def set_owner_window(self, hwnd: int) -> None:
        """记录本程序主窗口句柄，"立即刷新"结束后恢复它的前台。"""
        self._owner_hwnd = int(hwnd or 0)

    def set_process_map(self, process_map: dict[str, tuple[str, ...]]) -> None:
        if process_map:
            self._process_map = dict(process_map)

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------

    @property
    def pending(self) -> bool:
        return bool(self._pending)

    def game_processes(self, game_name: str) -> tuple[str, ...]:
        return tuple(self._process_map.get(game_name, ()))

    def clear(self) -> None:
        self._pending.clear()

    # ------------------------------------------------------------------
    # Business
    # ------------------------------------------------------------------

    def request(self, game_name: str) -> bool:
        """登记一次"切换 MOD 后需要刷新"。

        返回是否成功排入队列（功能未启用、非 Windows、或该游戏没有配置进程名时
        返回 False）。开启"立即刷新"时会顺带尝试马上发一次；即使那一次没成功
        （比如游戏窗口还没建立），标记也会留在队列里，由 focus 触发兜底。
        """
        if not self._enabled or not winapi.available():
            return False
        names = self.game_processes(game_name)
        if not names:
            return False
        self._pending = {n.lower() for n in names}
        if self._immediate:
            self.flush_now()
        return True

    def poll(self) -> bool:
        """由定时器驱动：若游戏此刻正在前台，则补发一次刷新键。

        这是默认（无打扰）的路径 —— 你在 MOD Manager 里切好 MOD，切回游戏的那一
        瞬间它就自动完成了刷新。
        """
        if not self._pending or not self._on_focus or not winapi.available():
            return False
        current = winapi.foreground_process_name().lower()
        if current and current in self._pending:
            ok = winapi.send_key(self._hotkey_vk)
            self._pending.clear()
            return ok
        return False

    def flush_now(self) -> bool:
        """立即刷新：激活游戏窗口 → 发送刷新键 → 把前台还给本程序。

        只有真正把键发出去之后才会清掉待刷新标记。找不到游戏窗口或激活失败时
        标记保持原样，好让 focus 触发仍然有机会补上。
        """
        if not self._pending or not winapi.available():
            return False
        names = tuple(self._pending)
        hwnd = winapi.find_window_for_process(names)
        if not hwnd:
            return False

        sent = False
        try:
            if not winapi.activate_window(hwnd):
                return False
            # 给前台切换留一点点时间，否则按键可能仍落在本程序上
            time.sleep(0.05)
            sent = winapi.send_key(self._hotkey_vk)
        finally:
            if self._owner_hwnd:
                winapi.activate_window(self._owner_hwnd)
        if sent:
            self._pending.clear()
        return sent
