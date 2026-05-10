# -*- coding: utf-8 -*-
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from .constants import THUMB_SIZE
from .models import ModEntry


class ModCard(QFrame):
    toggled = Signal(object)

    def __init__(self, mod: ModEntry) -> None:
        super().__init__()
        self.mod = mod
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(320, 330)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.preview_label = QLabel()
        self.preview_label.setFixedSize(THUMB_SIZE)
        self.preview_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.preview_label, alignment=Qt.AlignCenter)

        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setFixedHeight(50)
        layout.addWidget(self.name_label)

        self.state_label = QLabel()
        self.state_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.state_label)

        self.refresh(mod)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.toggled.emit(self.mod)
        super().mousePressEvent(event)

    def refresh(self, mod: ModEntry) -> None:
        self.mod = mod
        bg = "#2a2a2a" if mod.disabled else "#f0f0f0"
        fg = "#999999" if mod.disabled else "#333333"
        state_fg = "#c62828" if mod.disabled else "#2e7d32"
        self.setStyleSheet(
            f"""
            ModCard {{
                background: {bg};
                border: 2px solid #b0b0b0;
            }}
            QLabel {{
                background: {bg};
                color: {fg};
            }}
            """
        )

        pix = QPixmap(mod.preview_path) if mod.preview_path else QPixmap()
        if not pix.isNull():
            self.preview_label.setPixmap(pix.scaled(THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.preview_label.setText("")
        else:
            self.preview_label.setPixmap(QPixmap())
            self.preview_label.setText("No Preview")

        self.name_label.setText(mod.display_name)
        self.state_label.setText("Disabled" if mod.disabled else "Enabled")
        self.state_label.setStyleSheet(f"color: {state_fg}; background: {bg};")
