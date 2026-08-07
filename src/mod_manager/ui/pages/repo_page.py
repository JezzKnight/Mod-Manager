from __future__ import annotations

import os
import shutil

from PySide6 import QtCore
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    CardWidget,
    ComboBox,
    FlowLayout,
    FluentIcon,
    PrimaryPushButton,
    PushButton,
    ScrollArea,
    ToolButton,
    qconfig,
)
from qfluentwidgets.common.style_sheet import isDarkTheme

from ...config.constants import GAME_NAMES
from ...services.character_service import CharacterService
from ...config.settings import ConfigService


class _CharPicker(QWidget):
    character_selected = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(360, 240)
        self._config = ConfigService()
        self._service = CharacterService()

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(4)

        self._game_selector = ComboBox(self)
        enabled_games = self._config.load_game_enabled()
        for name in GAME_NAMES:
            if self._config.get_game_folder(name) and enabled_games.get(name, True):
                self._game_selector.addItem(name)
        self._game_selector.currentTextChanged.connect(self.load_characters)
        root.addWidget(self._game_selector)

        self._scroll = ScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._scroll.viewport().setStyleSheet("background: transparent;")
        self._container = QWidget()
        self._container.setStyleSheet("background: transparent;")
        self._flow = FlowLayout(self._container)
        self._scroll.setWidget(self._container)
        root.addWidget(self._scroll, 1)

        enabled = self._config.load_game_enabled()
        first = next((n for n in GAME_NAMES if self._config.get_game_folder(n) and enabled.get(n, True)), None)
        if first:
            self._game_selector.setCurrentText(first)
            self.load_characters(first)

    def load_characters(self, game_name: str) -> None:
        while self._flow.count():
            w = self._flow.takeAt(0)
            if w:
                w.deleteLater()
        folder = self._config.get_game_folder(game_name)
        if not folder:
            return
        for c in self._service.list_characters(folder, game_name):
            card = _CharAvatarCard(c)
            card.clicked.connect(lambda checked=None, path=c.path: self._on_picked(path))
            self._flow.addWidget(card)

    def showEvent(self, event) -> None:
        dark = isDarkTheme()
        self.setStyleSheet(
            f"_CharPicker {{"
            f"  background: {'#2a2a2a' if dark else '#ffffff'};"
            f"  border: 1px solid {'#505050' if dark else '#d0d0d0'};"
            f"  border-radius: 8px;"
            f"}}"
        )
        super().showEvent(event)

    def _on_picked(self, path: str) -> None:
        self.character_selected.emit(path)
        self.hide()


class _CharAvatarCard(CardWidget):
    clicked = Signal(str)

    def __init__(self, character) -> None:
        super().__init__()
        self._char_path = character.path
        self.setFixedSize(72, 72)
        self.setCursor(Qt.PointingHandCursor)
        self.setBorderRadius(6)
        dark = isDarkTheme()
        self.setStyleSheet(
            f"_CharAvatarCard {{ background: {'#2a2a2a' if dark else '#f5f5f5'}; }}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        avatar = QLabel()
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setFixedSize(58, 58)
        pix = QPixmap(character.icon_path)
        if not pix.isNull():
            avatar.setPixmap(pix.scaled(58, 58, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            avatar.setText(character.name[0])
        color = "#ffffff" if isDarkTheme() else "#333333"
        avatar.setStyleSheet(f"color: {color}; border: none; background: transparent;")
        layout.addWidget(avatar, 0, Qt.AlignCenter)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit(self._char_path)
            return
        super().mouseReleaseEvent(event)


class RepositoryPage(QWidget):
    extract_requested = Signal(list)
    move_requested = Signal(str, str)

    def __init__(self) -> None:
        super().__init__()

        self._config = ConfigService()

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.addStretch()
        self.move_btn = PushButton("移动")
        self.move_btn.clicked.connect(self._on_move_clicked)
        toolbar.addWidget(self.move_btn)
        self.extract_btn = PushButton("解压")
        self.extract_btn.clicked.connect(self._on_extract_clicked)
        toolbar.addWidget(self.extract_btn)
        self.delete_btn = PushButton("删除")
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        toolbar.addWidget(self.delete_btn)
        self.refresh_btn = ToolButton(FluentIcon.SYNC, self)
        self.refresh_btn.setFixedSize(48, 34)
        self.refresh_btn.setIconSize(QtCore.QSize(20, 20))
        self.refresh_btn.clicked.connect(lambda: self.load_folder(self._folder))
        toolbar.addWidget(self.refresh_btn)

        from PySide6.QtGui import QFont
        font = QFont()
        font.setPointSize(12)
        for btn in (self.move_btn, self.extract_btn, self.delete_btn):
            btn.setFont(font)
        root.addLayout(toolbar)

        # File list
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_list.setFrameShape(QListWidget.NoFrame)
        self.file_list.itemSelectionChanged.connect(self._update_buttons)
        root.addWidget(self.file_list, 1)

        self._update_buttons()
        self._picker = _CharPicker()
        self._picker.character_selected.connect(self._on_character_picked)
        self._pending_paths: list[str] = []

        self._apply_theme()
        qconfig.themeChanged.connect(self._apply_theme)

    _ARCHIVE_EXTS = {".zip", ".rar", ".7z"}

    def _update_buttons(self) -> None:
        has_folder = False
        has_archive = False
        has_any = False
        for item in self.file_list.selectedItems():
            path = item.data(Qt.UserRole)
            if not path:
                continue
            has_any = True
            if os.path.isdir(path):
                has_folder = True
            elif os.path.splitext(path)[1].lower() in self._ARCHIVE_EXTS:
                has_archive = True
        self.move_btn.setEnabled(has_folder)
        self.extract_btn.setEnabled(has_archive)
        self.delete_btn.setEnabled(has_any)

    def _on_delete_clicked(self) -> None:
        for item in self.file_list.selectedItems():
            path = item.data(Qt.UserRole)
            if not path:
                continue
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            except OSError:
                pass
        self.load_folder(self._folder)

    def _on_extract_clicked(self) -> None:
        paths = []
        for item in self.file_list.selectedItems():
            path = item.data(Qt.UserRole)
            if path and os.path.isfile(path):
                paths.append(path)
        if paths:
            self.extract_requested.emit(paths)

    def _on_move_clicked(self) -> None:
        if self._picker.isVisible():
            self._picker.hide()
            return
        self._pending_paths = []
        for item in self.file_list.selectedItems():
            path = item.data(Qt.UserRole)
            if path and os.path.exists(path):
                self._pending_paths.append(path)
        if self._pending_paths:
            pos = self.move_btn.mapToGlobal(self.move_btn.rect().bottomLeft())
            self._picker.move(pos)
            self._picker.show()

    def _on_character_picked(self, dest_path: str) -> None:
        for file_path in self._pending_paths:
            try:
                shutil.move(file_path, os.path.join(dest_path, os.path.basename(file_path)))
            except OSError:
                pass
        self._pending_paths = []
        self.load_folder(self._folder)

    def load_folder(self, folder: str) -> None:
        self._folder = folder
        self.file_list.clear()
        if not folder or not os.path.isdir(folder):
            return
        try:
            for entry in sorted(os.scandir(folder), key=lambda e: (not e.is_dir(), e.name.lower())):
                if entry.name.startswith("."):
                    continue
                prefix = "📁 " if entry.is_dir() else "   "
                item = QListWidgetItem(f"{prefix}{entry.name}")
                item.setData(Qt.UserRole, entry.path)
                self.file_list.addItem(item)
        except OSError:
            pass

    def _apply_theme(self) -> None:
        dark = isDarkTheme()
        self.file_list.setStyleSheet(
            f"QListWidget {{"
            f"  background: {'#1e1e1e' if dark else '#ffffff'};"
            f"  color: {'#dcdcdc' if dark else '#333333'};"
            f"  border: 1px solid {'#333333' if dark else '#d0d0d0'};"
            f"  border-radius: 6px;"
            f"  font-size: 16px;"
            f"}}"
            f"QListWidget::item:selected {{"
            f"  background: {'#094771' if dark else '#cce5ff'};"
            f"}}"
        )
