from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication
from qfluentwidgets import setTheme, Theme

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
    setTheme(Theme.DARK)

    window = ModManagerWindow()
    window.show()
    _apply_rounded_corners(int(window.winId()))
    sys.exit(app.exec())
