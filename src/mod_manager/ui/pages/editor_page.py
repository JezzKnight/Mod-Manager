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
    FluentIcon,
    PrimaryPushButton,
    PushButton,
    TableWidget,
)

from ...config.constants import GAME_NAMES
from ..widgets.game_selector import GameSelector


class EditorPage(QWidget):
    game_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Toolbar (transparent container for game selector + actions)
        toolbar_card = QWidget(self)
        toolbar = QHBoxLayout(toolbar_card)
        toolbar.setContentsMargins(6, 6, 6, 6)
        toolbar.setSpacing(6)
        root.addWidget(toolbar_card)

        self._game_names: tuple[str, ...] = GAME_NAMES
        self.game_selector = GameSelector(self)
        self.game_selector.game_selected.connect(self.game_selected.emit)
        self.game_selector.set_games(self._game_names)
        toolbar.addWidget(self.game_selector)

        toolbar.addStretch()

        self.new_character_button = PrimaryPushButton(FluentIcon.ADD, "新增角色")
        toolbar.addWidget(self.new_character_button)

        self.import_json_button = PushButton(FluentIcon.DOCUMENT, "Import JSON")
        toolbar.addWidget(self.import_json_button)

        self.character_table = TableWidget(self)
        self.character_table.setColumnCount(5)
        self.character_table.setHorizontalHeaderLabels(("头像", "角色姓名", "模组数量", "展示", "角色管理"))
        self.character_table.verticalHeader().setVisible(False)
        self.character_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.character_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        # 头像列固定
        self.character_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.character_table.setColumnWidth(0, 100)
        # 角色姓名列自适应剩余宽度：整表随窗口适配，无需横向滚动即可看到操作按钮
        self.character_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.character_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
        self.character_table.setColumnWidth(2, 90)
        self.character_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Interactive)
        self.character_table.setColumnWidth(3, 90)
        self.character_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Interactive)
        self.character_table.setColumnWidth(4, 360)
        self.character_table.horizontalHeader().setFixedHeight(35)
        root.addWidget(self.character_table, 1)

    def set_active_game(self, name: str) -> None:
        self.game_selector.set_active_game(name)

    def set_games(self, game_names: tuple[str, ...]) -> None:
        self._game_names = game_names
        self.game_selector.set_games(game_names)
