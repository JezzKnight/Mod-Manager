# -*- coding: utf-8 -*-
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .controller import ModManagerWindow


def main() -> None:
    app = QApplication(sys.argv)
    window = ModManagerWindow()
    window.show()
    sys.exit(app.exec())
