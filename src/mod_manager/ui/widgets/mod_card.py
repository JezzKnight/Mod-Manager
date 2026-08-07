from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import ElevatedCardWidget

from ...models.mod_entry import ModEntry
from ...utils.ini_parser import parse_shortcuts

PREVIEW_MAX = 300
PANEL_WIDTH = 200


class ModCard(ElevatedCardWidget):
    toggled = Signal(object)

    def __init__(self, mod: ModEntry) -> None:
        super().__init__()
        self.mod = mod
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(350)
        self.setMinimumWidth(320)
        self.setBorderRadius(8)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # --- left: card body ---
        self._body = QWidget()
        self._body.setAttribute(Qt.WA_StyledBackground, True)
        self._body.setMinimumWidth(320)
        layout = QVBoxLayout(self._body)
        layout.setContentsMargins(10, 10, 10, 6)
        layout.setSpacing(4)

        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(200)
        layout.addWidget(self.preview_label, 1, Qt.AlignCenter)

        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setFixedHeight(28)
        layout.addWidget(self.name_label)

        outer.addWidget(self._body)

        # --- right: shortcut panel ---
        self._panel = self._build_shortcut_panel()
        self._panel.setVisible(False)
        outer.addWidget(self._panel)

        self.refresh(mod)

    # ------------------------------------------------------------------
    # Shortcut panel
    # ------------------------------------------------------------------

    def _build_shortcut_panel(self) -> QFrame:
        panel = QFrame()
        panel.setFixedWidth(PANEL_WIDTH)
        panel.setStyleSheet("background: #f5f5f5; border-left: 1px solid #d0d0d0;")

        pl = QVBoxLayout(panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(8, 6, 6, 4)
        header.setSpacing(4)

        title = QLabel("快捷键")
        header.addWidget(title)
        header.addStretch()

        pl.addLayout(header)

        self._shortcut_list = QListWidget()
        self._shortcut_list.setFrameShape(QFrame.NoFrame)
        self._shortcut_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._shortcut_list.setStyleSheet("background: #f5f5f5; border: none;")
        pl.addWidget(self._shortcut_list, 1)

        return panel

    def _populate_shortcuts(self) -> None:
        self._shortcut_list.clear()
        shortcuts = parse_shortcuts(self.mod.path)
        for sc in shortcuts:
            row = QWidget()
            row.setStyleSheet("background: transparent;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(10, 2, 10, 2)
            rl.setSpacing(8)

            label_w = QLabel(sc.label)
            rl.addWidget(label_w)
            rl.addStretch()
            key_w = QLabel(sc.key)
            rl.addWidget(key_w)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self._shortcut_list.addItem(item)
            self._shortcut_list.setItemWidget(item, row)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.toggled.emit(self.mod)
        super().mousePressEvent(event)

    def refresh(self, mod: ModEntry) -> None:
        self.mod = mod
        self.preview_label.setPixmap(QPixmap())
        self.preview_label.setText("Loading...")
        self.name_label.setText(mod.display_name)
        if mod.disabled:
            self.name_label.setStyleSheet("color: #ef5350; font-weight: bold;")
            self._panel.setVisible(False)
            self.setMinimumWidth(320)
        else:
            self.name_label.setStyleSheet("color: #66bb6a; font-weight: bold;")
            self._populate_shortcuts()
            self._panel.setVisible(True)
            self.setMinimumWidth(320 + PANEL_WIDTH)
        self.updateGeometry()

    def set_preview_pixmap(self, pixmap: QPixmap) -> None:
        scaled = pixmap.scaled(PREVIEW_MAX, PREVIEW_MAX, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview_label.setPixmap(scaled)
        self.preview_label.setText("")

    def set_no_preview(self) -> None:
        self.preview_label.setPixmap(QPixmap())
        self.preview_label.setText("No Preview")
