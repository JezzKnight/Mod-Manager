from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    CardWidget,
    FluentIcon,
    ScrollArea,
    SegmentedWidget,
    SwitchButton,
    ToolButton,
    qconfig,
)
from qfluentwidgets.common.style_sheet import isDarkTheme

from ...config.constants import GAME_NAMES


class HomePage(QWidget):
    game_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 0, 8, 0)
        root.setSpacing(4)

        # Character group card
        # --- Toolbar ---
        self.home_toolbar = CardWidget(self)
        toolbar_layout = QHBoxLayout(self.home_toolbar)
        toolbar_layout.setContentsMargins(6, 6, 6, 6)
        toolbar_layout.setSpacing(6)
        root.addWidget(self.home_toolbar, 0)

        # Game selector
        self._game_names: tuple[str, ...] = GAME_NAMES
        self.game_selector = SegmentedWidget(self)
        for name in self._game_names:
            self.game_selector.addItem(routeKey=name, text=name, onClick=lambda _checked=None, n=name: self.game_selected.emit(n))
        toolbar_layout.addWidget(self.game_selector)

        toolbar_layout.addStretch()

        self.pin_switch = SwitchButton(self)
        self.pin_switch.setText("置顶")
        self.pin_switch.setOnText("置顶")
        self.pin_switch.setOffText("置顶")
        toolbar_layout.addWidget(self.pin_switch)

        # --- Character bar ---
        # Character bar: left arrow + scroll area + right arrow
        char_row = QHBoxLayout()
        char_row.setSpacing(4)

        self.char_left_btn = ToolButton(FluentIcon.CARE_LEFT_SOLID, self)
        self.char_left_btn.setFixedSize(32, 32)
        self.char_left_btn.clicked.connect(self._char_scroll_left)
        char_row.addWidget(self.char_left_btn, 0, Qt.AlignVCenter)

        self.char_scroll = ScrollArea(self)
        self.char_scroll.setWidgetResizable(True)
        self.char_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.char_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.char_scroll.setFixedHeight(90)
        self.char_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.char_scroll.viewport().setStyleSheet("background: transparent;")
        self.char_scroll.wheelEvent = self._char_scroll_wheel
        self.char_container = QWidget()
        self.char_container.setStyleSheet("background: transparent;")
        self.char_layout = QHBoxLayout(self.char_container)
        self.char_layout.setContentsMargins(2, 2, 2, 2)
        self.char_layout.setSpacing(4)
        self.char_layout.addStretch()
        self.char_scroll.setWidget(self.char_container)
        char_row.addWidget(self.char_scroll, 1)

        self.char_right_btn = ToolButton(FluentIcon.CARE_RIGHT_SOLID, self)
        self.char_right_btn.setFixedSize(32, 32)
        self.char_right_btn.clicked.connect(self._char_scroll_right)
        char_row.addWidget(self.char_right_btn, 0, Qt.AlignVCenter)

        root.addLayout(char_row)

        # --- Mod viewer ---
        from ..widgets.mod_viewer import ModViewer

        self.mod_viewer = ModViewer(self)
        root.addWidget(self.mod_viewer, 1)

        self.status_label = QLabel("Ready")
        root.addWidget(self.status_label, 0)

        qconfig.themeChanged.connect(self._apply_theme)
        self._apply_theme()

    def _char_scroll_wheel(self, event) -> None:
        delta = event.angleDelta().y()
        bar = self.char_scroll.horizontalScrollBar()
        bar.setValue(bar.value() - delta)
        event.accept()

    def _char_scroll_left(self) -> None:
        bar = self.char_scroll.horizontalScrollBar()
        bar.setValue(bar.value() - 120)

    def _char_scroll_right(self) -> None:
        bar = self.char_scroll.horizontalScrollBar()
        bar.setValue(bar.value() + 120)

    def _apply_theme(self) -> None:
        dark = isDarkTheme()
        self.status_label.setStyleSheet(
            f"color: {'#cccccc' if dark else '#666666'}; padding: 4px 8px;"
        )

    def set_active_game(self, name: str) -> None:
        self.game_selector.blockSignals(True)
        self.game_selector.setCurrentItem(name)
        self.game_selector.blockSignals(False)

    def set_games(self, game_names: tuple[str, ...]) -> None:
        self._game_names = game_names
        self.game_selector.clear()
        for name in game_names:
            self.game_selector.addItem(routeKey=name, text=name, onClick=lambda _checked=None, n=name: self.game_selected.emit(n))
