from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)


class EditorPage:
    def build(self) -> QWidget:
        page = QWidget()

        root = QVBoxLayout(page)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        toolbar = QHBoxLayout()
        root.addLayout(toolbar)

        self.back_button = QPushButton("Back")
        toolbar.addWidget(self.back_button)

        self.new_character_button = QPushButton("新增角色")
        toolbar.addWidget(self.new_character_button)

        self.import_json_button = QPushButton("Import JSON")
        toolbar.addWidget(self.import_json_button)

        self.import_avatar_button = QPushButton("导入头像")
        toolbar.addWidget(self.import_avatar_button)
        toolbar.addStretch()

        self.character_table = QTableWidget(0, 4)
        self.character_table.setHorizontalHeaderLabels(("Image", "Name", "", "Edit File"))
        self.character_table.verticalHeader().setVisible(False)
        self.character_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.character_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.character_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.character_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.character_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.character_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.character_table.horizontalHeader().setFixedHeight(24)
        root.addWidget(self.character_table, 1)

        return page
