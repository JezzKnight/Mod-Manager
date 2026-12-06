"""与 3DMigoto 刷新相关的 Windows API 封装（纯 ctypes，不依赖 Qt）。

为什么需要这一层
----------------
3DMigoto 注入在游戏进程内，靠 ``GetAsyncKeyState`` **轮询全局键盘状态**来识别
按键（见其 ``input.cpp`` 的 ``VKInputButton::CheckState``），因此用 ``SendInput``
注入的按键它一定读得到 —— 但它还有一个前置门槛：

.. code-block:: c

    static bool CheckForegroundWindow() {
        DWORD pid;
        if (!G->check_foreground_window) return true;
        GetWindowThreadProcessId(GetForegroundWindow(), &pid);
        return (pid == GetCurrentProcessId());
    }

即 **只有前台窗口属于游戏进程时，它才会处理按键**。这就是本模块要提供
``foreground_process_name()``（判断游戏是否已在前台）与 ``activate_window()``
（必要时把游戏切到前台）的原因。

注意 ``check_foreground_window`` 在 3DMigoto 源码里的默认值是 false，是
XXMI 生成的 ``d3dx.ini`` 把它显式设成了 1。

模块在非 Windows 平台上静默降级：``available()`` 返回 False，所有操作均为空操作，
以便测试套件能在其他环境运行。
"""

from __future__ import annotations

import ctypes
import os
import time
from typing import Callable, Iterable

try:  # pragma: no cover - platform guard
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _AVAILABLE = True
except (AttributeError, OSError):  # pragma: no cover - non-Windows
    _user32 = None  # type: ignore[assignment]
    _kernel32 = None  # type: ignore[assignment]
    _AVAILABLE = False

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SW_RESTORE = 9
VK_MENU = 0x12  # Alt

# 注入按键时「按下」到「抬起」之间必须留出的时间（毫秒）。
# 见 send_key() 的说明 —— 这个值不能是 0。
KEY_HOLD_MS = 100

if _AVAILABLE:
    from ctypes import wintypes

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("union", _INPUTUNION)]

    _ENUMWINDOWSPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
    )
else:  # pragma: no cover - non-Windows
    _INPUT = None  # type: ignore[assignment]
    _ENUMWINDOWSPROC = None  # type: ignore[assignment]


def available() -> bool:
    """本模块的 Windows 功能是否可用（非 Windows 平台为 False）。"""
    return _AVAILABLE


def foreground_process_name() -> str:
    """当前前台窗口所属进程的可执行文件名（如 ``ZenlessZoneZero.exe``）。

    没有前台窗口、或无权查询该进程时返回空字符串。
    """
    if not _AVAILABLE:
        return ""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return ""
    pid = ctypes.c_ulong(0)
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return process_name(int(pid.value))


def process_name(pid: int) -> str:
    """把进程 ID 解析为可执行文件名（不含路径）；失败返回空字符串。"""
    if not _AVAILABLE or pid <= 0:
        return ""
    handle = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = ctypes.c_ulong(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        ok = _kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        return os.path.basename(buf.value) if ok else ""
    finally:
        _kernel32.CloseHandle(handle)


def find_window_for_process(names: Iterable[str]) -> int:
    """找到属于给定进程名之一、且可见的顶层窗口句柄；找不到返回 0。

    进程名比较不区分大小写。用于"立即刷新"时把游戏窗口切到前台。
    """
    if not _AVAILABLE:
        return 0
    wanted = {n.lower() for n in names if n}
    if not wanted:
        return 0

    found: list[int] = []

    def _callback(hwnd, _lparam):
        if found:
            return False
        pid = ctypes.c_ulong(0)
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if int(pid.value) <= 0:
            return True
        if process_name(int(pid.value)).lower() in wanted:
            if _user32.IsWindowVisible(hwnd):
                found.append(int(hwnd))
                return False
        return True

    _user32.EnumWindows(_ENUMWINDOWSPROC(_callback), 0)
    return found[0] if found else 0


def activate_window(hwnd: int) -> bool:
    """把窗口切到前台。

    ``SetForegroundWindow`` 会被 Windows 的**前台锁定**拒绝：除非调用进程此刻
    就是前台进程，否则它直接返回失败（实测确认过）。先轻点一下 Alt 键即可解除
    这个锁定 —— 这是 Windows 上沿用了很多年的惯用做法。
    """
    if not _AVAILABLE or not hwnd:
        return False
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, SW_RESTORE)
    _user32.keybd_event(VK_MENU, 0, 0, 0)
    ok = _user32.SetForegroundWindow(hwnd)
    _user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    return bool(ok)


def _key_event(vk: int, key_up: bool):
    entry = _INPUT()
    entry.type = INPUT_KEYBOARD
    entry.union.ki.wVk = vk
    entry.union.ki.wScan = 0
    entry.union.ki.dwFlags = KEYEVENTF_KEYUP if key_up else 0
    entry.union.ki.time = 0
    entry.union.ki.dwExtraInfo = None
    return entry


def send_key(vk: int, hold_ms: int = KEY_HOLD_MS) -> bool:
    """注入一次按键：按下 → 保持 ``hold_ms`` → 抬起。成功返回 True。

    **为什么必须留出保持时间**：3DMigoto 是按帧轮询 ``GetAsyncKeyState`` 来识别
    按键的（其 ``input.cpp`` 的 ``VKInputButton::CheckState``）。如果把「按下」和
    「抬起」放进同一次 ``SendInput`` 调用，两者间隔不到 1 毫秒，整个按键极可能
    完整地落在两帧之间 —— 3DMigoto 下一帧再轮询时键已经抬起，这次操作被彻底
    跳过，表现得就像什么都没发生。

    以绝区零 + ZZMI 实测（观察其 ``d3d11_log.txt`` 增长，重载会重新解析全部
    ini，因此会产生大量日志）::

        瞬时 press+release : 日志 +0 字节      ← 未被识别
        保持 100 ms        : 日志 +3.2 MB      ← 成功触发重载

    真实键盘的按下时长通常有几十毫秒，所以人手按键永远不会遇到这个问题。
    """
    if not _AVAILABLE or not (0 < vk < 256):
        return False
    down = (_INPUT * 1)(_key_event(vk, False))
    up = (_INPUT * 1)(_key_event(vk, True))
    if _user32.SendInput(1, down, ctypes.sizeof(_INPUT)) != 1:
        return False
    time.sleep(max(0, int(hold_ms)) / 1000.0)
    return _user32.SendInput(1, up, ctypes.sizeof(_INPUT)) == 1
