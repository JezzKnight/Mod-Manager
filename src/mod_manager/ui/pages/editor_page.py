from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    CardWidget,
    FluentIcon,
    PrimaryPushButton,
    PushButton,
    SegmentedWidget,
    TableWidget,
)

from ...config.constants import GAME_NAMES


class EditorPage(QWidget):
    game_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Toolbar in a card
        toolbar_card = CardWidget(self)
        toolbar = QHBoxLayout(toolbar_card)
        toolbar.setContentsMargins(6, 6, 6, 6)
        toolbar.setSpacing(6)
        root.addWidget(toolbar_card)

        self._game_names: tuple[str, ...] = GAME_NAMES
        self.game_selector = SegmentedWidget(self)
        for name in self._game_names:
            self.game_selector.addItem(routeKey=name, text=name, onClick=lambda _checked=None, n=name: self.game_selected.emit(n))
        toolbar.addWidget(self.game_selector)

        toolbar.addStretch()

        self.new_character_button = PrimaryPushButton(FluentIcon.ADD, "新增角色")
        toolbar.addWidget(self.new_character_button)

        self.import_json_button = PushButton(FluentIcon.DOCUMENT, "Import JSON")
        toolbar.addWidget(self.import_json_button)

        self.character_table = TableWidget(self)
        self.character_table.setColumnCount(5)
        self.character_table.setHorizontalHeaderLabels(("Image", "Name", "Mods", "Show", "Edit File"))
        self.character_table.verticalHeader().setVisible(False)
        self.character_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.character_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.character_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.character_table.setColumnWidth(0, 100)
        self.character_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Interactive)
        self.character_table.setColumnWidth(1, 750)
        self.character_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
        self.character_table.setColumnWidth(2, 100)
        self.character_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Interactive)
        self.character_table.setColumnWidth(3, 100)
        self.character_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Interactive)
        self.character_table.setColumnWidth(4, 450)
        self.character_table.horizontalHeader().setFixedHeight(35)
        root.addWidget(self.character_table, 1)

    def set_active_game(self, name: str) -> None:
        self.game_selector.blockSignals(True)
        self.game_selector.setCurrentItem(name)
        self.game_selector.blockSignals(False)

    def set_games(self, game_names: tuple[str, ...]) -> None:
        self._game_names = game_names
        self.game_selector.clear()
        for name in game_names:
            self.game_selector.addItem(routeKey=name, text=name, onClick=lambda _checked=None, n=name: self.game_selected.emit(n))
