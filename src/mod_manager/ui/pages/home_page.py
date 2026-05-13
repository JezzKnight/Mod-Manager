from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..styles import FOLDER_BUTTON_STYLE, HOME_TOOLBAR_STYLE


class HomePage:
    def build(self) -> QWidget:
        page = QWidget()

        root = QVBoxLayout(page)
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
        self.home_toolbar.setStyleSheet(HOME_TOOLBAR_STYLE)

        toolbar_layout = QHBoxLayout(self.home_toolbar)
        toolbar_layout.setContentsMargins(6, 6, 6, 6)
        toolbar_layout.setSpacing(6)
        char_layout.addWidget(self.home_toolbar)

        self.choose_folder_button = QPushButton("\U0001f4c1")
        self.choose_folder_button.setFixedWidth(36)
        self.choose_folder_button.setStyleSheet(FOLDER_BUTTON_STYLE)
        toolbar_layout.addWidget(self.choose_folder_button)

        self.path_label = QLabel("No main folder selected")
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        toolbar_layout.addWidget(self.path_label, 1)

        self.edit_characters_button = QPushButton("Edit Characters")
        toolbar_layout.addWidget(self.edit_characters_button)

        self.add_mod_button = QPushButton("Add Mod")
        toolbar_layout.addWidget(self.add_mod_button)

        self.refresh_button = QPushButton("↻")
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

        return page
