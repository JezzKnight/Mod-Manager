from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication

from .ui.main_window import ModManagerWindow


def _apply_rounded_corners(hwnd: int) -> None:
    try:
        DWMWA_WINDOW_CORNER_PREFERENCE = 33
        DWMWCP_ROUND = 2
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(ctypes.c_int(DWMWCP_ROUND)),
            ctypes.sizeof(ctypes.c_int),
        )
    except Exception:
        pass


def main() -> None:
    app = QApplication(sys.argv)
    # 默认浅色主题（qfluentwidgets 默认）；设置页可切换深色，选择会持久化记忆

    window = ModManagerWindow()
    window.show()
    _apply_rounded_corners(int(window.winId()))
    sys.exit(app.exec())
