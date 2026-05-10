# -*- coding: utf-8 -*-
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from .constants import APP_TITLE


class ModManagerUi:
    """Builds the widget tree and exposes named widgets to the controller."""

    def setup_ui(self, window) -> None:
        window.setWindowTitle(APP_TITLE)
        window.resize(1600, 900)
        window.setMinimumSize(900, 600)

        self.stack = QStackedWidget()
        window.setCentralWidget(self.stack)

        self.home_page = QWidget()
        self.editor_page = QWidget()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.editor_page)

        self._build_home_page()
        self._build_editor_page()

    def _build_home_page(self) -> None:
        root = QVBoxLayout(self.home_page)
        root.setContentsMargins(8, 0, 8, 0)
        root.setSpacing(4)

        char_group = QFrame()
        char_group.setFrameShape(QFrame.StyledPanel)
        char_layout = QVBoxLayout(char_group)
        char_layout.setContentsMargins(4, 4, 4, 4)
        char_layout.setSpacing(4)
        root.addWidget(char_group, 0)

        self.home_toolbar = QFrame()
        self.home_toolbar.setObjectName("homeToolbar")
        self.home_toolbar.setStyleSheet(
            """
            #homeToolbar {
                background: #263238;
            }
            #homeToolbar QLabel {
                color: #ffffff;
                background: transparent;
            }
            #homeToolbar QPushButton {
                background: #455a64;
                color: #ffffff;
                border: 1px solid #607d8b;
                padding: 5px 10px;
                font: 9pt "Segoe UI";
            }
            #homeToolbar QPushButton:hover {
                background: #546e7a;
            }
            """
        )
        toolbar_layout = QHBoxLayout(self.home_toolbar)
        toolbar_layout.setContentsMargins(6, 6, 6, 6)
        toolbar_layout.setSpacing(6)
        char_layout.addWidget(self.home_toolbar)

        self.choose_folder_button = QPushButton("\U0001f4c1")
        self.choose_folder_button.setFixedWidth(36)
        self.choose_folder_button.setStyleSheet(
            """
            QPushButton {
                background: #ffd54f;
                color: #111111;
                border: 1px solid #f9a825;
                padding: 4px;
                font: 11pt "Segoe UI Emoji";
            }
            QPushButton:hover {
                background: #ffca28;
            }
            """
        )
        toolbar_layout.addWidget(self.choose_folder_button)

        self.path_label = QLabel("No main folder selected")
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        toolbar_layout.addWidget(self.path_label, 1)

        self.edit_characters_button = QPushButton("Edit Characters")
        toolbar_layout.addWidget(self.edit_characters_button)

        self.add_mod_button = QPushButton("Add Mod")
        toolbar_layout.addWidget(self.add_mod_button)

        self.refresh_button = QPushButton("\u21bb")
        self.refresh_button.setFixedWidth(36)
        toolbar_layout.addWidget(self.refresh_button)

        self.char_scroll = QScrollArea()
        self.char_scroll.setWidgetResizable(True)
        self.char_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.char_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.char_scroll.setFixedHeight(150)
        self.char_scroll.setFrameShape(QFrame.NoFrame)
        self.char_container = QWidget()
        self.char_layout = QHBoxLayout(self.char_container)
        self.char_layout.setContentsMargins(2, 2, 2, 2)
        self.char_layout.setSpacing(4)
        self.char_layout.addStretch()
        self.char_scroll.setWidget(self.char_container)
        char_layout.addWidget(self.char_scroll)

        self.mod_scroll = QScrollArea()
        self.mod_scroll.setWidgetResizable(True)
        self.mod_scroll.setFrameShape(QFrame.NoFrame)
        self.mod_scroll.setStyleSheet("QScrollArea { background: #ffffff; }")
        self.mod_container = QWidget()
        self.mod_container.setStyleSheet("background: #ffffff;")
        self.mod_grid = QGridLayout(self.mod_container)
        self.mod_grid.setContentsMargins(8, 8, 8, 8)
        self.mod_grid.setSpacing(8)
        self.mod_scroll.setWidget(self.mod_container)
        root.addWidget(self.mod_scroll, 1)

        self.status_label = QLabel("Ready")
        self.status_label.setFrameShape(QFrame.StyledPanel)
        root.addWidget(self.status_label, 0)

    def _build_editor_page(self) -> None:
        root = QVBoxLayout(self.editor_page)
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
