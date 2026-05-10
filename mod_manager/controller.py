# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QToolButton,
)

from .constants import ARCHIVE_FILTER, CHAR_AVATAR_SIZE, EDITOR_AVATAR_SIZE, IMAGE_FILTER
from .models import Character, ModEntry
from .paths import base_dir, ensure_app_directories, window_icon_path
from .services import ConfigService, ModFileService, is_dir, parse_character_list
from .ui import ModManagerUi
from .widgets import ModCard


class ModManagerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ui = ModManagerUi()
        self.ui.setup_ui(self)

        self.config_service = ConfigService()
        self.mod_service = ModFileService()

        self.main_folder = ""
        self.characters: list[Character] = []
        self.selected_character_name: str | None = None

        ensure_app_directories()
        self.main_folder = self.config_service.load_main_folder()
        self.apply_window_icon()
        self.connect_signals()
        self.update_main_folder_label()
        self.scan_characters()

    @property
    def selected_character(self) -> Character | None:
        for character in self.characters:
            if character.name == self.selected_character_name:
                return character
        return None

    def connect_signals(self) -> None:
        self.ui.choose_folder_button.clicked.connect(self.choose_main_folder)
        self.ui.edit_characters_button.clicked.connect(self.show_editor)
        self.ui.add_mod_button.clicked.connect(self.add_mod_files)
        self.ui.refresh_button.clicked.connect(self.refresh_all)
        self.ui.back_button.clicked.connect(self.show_home)
        self.ui.new_character_button.clicked.connect(self.new_character)
        self.ui.import_json_button.clicked.connect(self.import_characters_json)
        self.ui.import_avatar_button.clicked.connect(self.import_character_avatar)

    def apply_window_icon(self) -> None:
        path = window_icon_path()
        if os.path.isfile(path):
            self.setWindowIcon(QIcon(path))

    def update_main_folder_label(self) -> None:
        if not self.main_folder:
            self.ui.path_label.setText("No main folder selected")
            self.ui.path_label.setStyleSheet("color: #cfd8dc;")
            return
        if not is_dir(self.main_folder):
            self.ui.path_label.setText(f"Main folder not found: {self.main_folder}")
            self.ui.path_label.setStyleSheet("color: #ff8a80;")
            return
        self.ui.path_label.setText(self.main_folder)
        self.ui.path_label.setStyleSheet("color: #ffffff;")

    def choose_main_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择模组主文件夹", self.main_folder or base_dir())
        if not path:
            return
        self.main_folder = os.path.normpath(path)
        self.config_service.save_main_folder(self.main_folder)
        self.scan_characters()

    def scan_characters(self) -> None:
        self.update_main_folder_label()
        if not self.main_folder or not is_dir(self.main_folder):
            self.characters = []
            self.selected_character_name = None
            self.rebuild_character_bar()
            self.rebuild_mod_grid()
            self.set_status("Please choose a main folder.")
            return

        self.characters = self.mod_service.list_characters(self.main_folder)
        if self.selected_character_name not in {character.name for character in self.characters}:
            self.selected_character_name = self.characters[0].name if self.characters else None
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    def rebuild_character_bar(self) -> None:
        while self.ui.char_layout.count():
            item = self.ui.char_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for character in self.characters:
            button = QToolButton()
            button.setCursor(Qt.PointingHandCursor)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setText(character.name)
            button.setFixedSize(180, 138)
            button.clicked.connect(lambda _checked=False, name=character.name: self.select_character(name))

            pix = QPixmap(character.icon_path)
            if not pix.isNull():
                button.setIcon(QIcon(pix.scaled(CHAR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
                button.setIconSize(CHAR_AVATAR_SIZE)

            if character.name == self.selected_character_name:
                button.setStyleSheet("QToolButton { background: #3d7dbe; color: #ffffff; border: 2px inset #2f5f91; }")
            else:
                button.setStyleSheet("QToolButton { background: #e8e8e8; color: #222222; border: 2px outset #bdbdbd; }")
            self.ui.char_layout.addWidget(button)

        self.ui.char_layout.addStretch()

    def select_character(self, name: str) -> None:
        if self.selected_character_name == name:
            return
        self.selected_character_name = name
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    def clear_mod_grid(self) -> None:
        while self.ui.mod_grid.count():
            item = self.ui.mod_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def rebuild_mod_grid(self) -> None:
        self.clear_mod_grid()
        character = self.selected_character
        if character is None:
            self.set_status("No characters.")
            return
        if not is_dir(character.path):
            self.set_status("Character folder does not exist.")
            return

        mods = self.mod_service.list_mods(character)
        if not mods:
            empty = QLabel("该角色下暂无模组文件夹")
            empty.setStyleSheet("background: #ffffff; color: #666666;")
            self.ui.mod_grid.addWidget(empty, 0, 0)
            self.ui.mod_grid.setRowStretch(1, 1)
            self.ui.mod_grid.setColumnStretch(1, 1)
            self.set_status(f"{character.name}: 0 mods.")
            return

        cols = 4
        for index, mod in enumerate(mods):
            row, col = divmod(index, cols)
            card = ModCard(mod)
            card.toggled.connect(self.toggle_mod)
            self.ui.mod_grid.addWidget(card, row, col, Qt.AlignTop)

        rows = (len(mods) + cols - 1) // cols
        self.ui.mod_grid.setRowStretch(rows, 1)
        self.ui.mod_grid.setColumnStretch(cols, 1)
        self.set_status(f"{character.name}: {len(mods)} mods.")

    def toggle_mod(self, mod: ModEntry) -> None:
        try:
            self.mod_service.toggle_mod(mod)
        except OSError as exc:
            QMessageBox.critical(self, "Rename failed", str(exc))
            return
        self.rebuild_mod_grid()
        self.set_status("Updated.")

    def show_editor(self) -> None:
        self.refresh_character_table()
        self.ui.stack.setCurrentWidget(self.ui.editor_page)

    def show_home(self) -> None:
        self.ui.stack.setCurrentWidget(self.ui.home_page)
        self.scan_characters()

    def refresh_character_table(self) -> None:
        if self.main_folder and is_dir(self.main_folder):
            self.characters = self.mod_service.list_characters(self.main_folder)
        else:
            self.characters = []

        self.ui.character_table.setRowCount(len(self.characters))
        for row, character in enumerate(self.characters):
            self.ui.character_table.setRowHeight(row, 72)

            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            pix = QPixmap(character.icon_path)
            if not pix.isNull():
                image_label.setPixmap(pix.scaled(EDITOR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                image_label.setText("-")
            self.ui.character_table.setCellWidget(row, 0, image_label)

            self.ui.character_table.setItem(row, 1, QTableWidgetItem(character.name))
            self.ui.character_table.setItem(row, 2, QTableWidgetItem(""))

            delete_btn = QPushButton("Delete File")
            delete_btn.setStyleSheet("QPushButton { color: #c62828; border: none; background: transparent; }")
            delete_btn.clicked.connect(lambda _checked=False, c=character: self.delete_character_file(c))
            self.ui.character_table.setCellWidget(row, 3, delete_btn)

    def new_character(self) -> None:
        if not self.main_folder:
            QMessageBox.warning(self, "提示", "请先选择主文件夹")
            return
        name, ok = QInputDialog.getText(self, "新建角色", "角色文件夹名称:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        try:
            character = self.mod_service.create_character(self.main_folder, name)
        except (ValueError, FileExistsError, OSError) as exc:
            QMessageBox.critical(self, "创建失败", str(exc))
            return

        self.selected_character_name = character.name
        self.scan_characters()
        self.refresh_character_table()

    def delete_character_file(self, character: Character) -> None:
        reply = QMessageBox.question(self, "确认", "是否删除当前角色文件")
        if reply != QMessageBox.Yes:
            return
        try:
            self.mod_service.delete_character(character)
        except OSError as exc:
            QMessageBox.critical(self, "删除失败", str(exc))
            return
        if self.selected_character_name == character.name:
            self.selected_character_name = None
        self.scan_characters()
        self.refresh_character_table()

    def import_characters_json(self) -> None:
        if not self.main_folder:
            QMessageBox.warning(self, "提示", "请先选择主文件夹")
            return
        path, _ = QFileDialog.getOpenFileName(self, "选择角色清单 JSON", base_dir(), "JSON (*.json);;All files (*.*)")
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as file:
                raw = json.load(file)
            if not parse_character_list(raw):
                QMessageBox.warning(self, "提示", 'JSON 中未找到角色列表，支持根数组或 {"characters": [...]}')
                return
            result = self.mod_service.import_characters_from_json(self.main_folder, path)
        except (json.JSONDecodeError, OSError) as exc:
            QMessageBox.critical(self, "读取失败", str(exc))
            return

        self.scan_characters()
        self.refresh_character_table()
        QMessageBox.information(self, "导入完成", f"共处理 {result.total} 个名称，新建文件夹 {result.created} 个")

    def import_character_avatar(self) -> None:
        character = self.selected_character
        if character is None:
            QMessageBox.information(self, "提示", "请先选择一个角色")
            return
        path, _ = QFileDialog.getOpenFileName(self, "选择角色头像", base_dir(), IMAGE_FILTER)
        if not path:
            return
        try:
            self.mod_service.import_avatar(character, path)
        except (ValueError, OSError) as exc:
            QMessageBox.critical(self, "导入失败", str(exc))
            return
        self.scan_characters()
        self.refresh_character_table()
        self.set_status("Avatar imported.")

    def add_mod_files(self) -> None:
        character = self.selected_character
        if character is None:
            QMessageBox.information(self, "提示", "请先选择一个角色")
            return
        paths, _ = QFileDialog.getOpenFileNames(self, "选择 MOD 文件", base_dir(), ARCHIVE_FILTER)
        if not paths:
            return
        result = self.mod_service.import_mod_archives(character, paths)
        if result.errors:
            QMessageBox.warning(self, "部分导入失败", "\n".join(result.errors[:6]))
        self.set_status(f"Imported {result.created} mod file(s).")

    def refresh_all(self) -> None:
        self.scan_characters()
        self.set_status("Refreshed.")

    def set_status(self, text: str) -> None:
        self.ui.status_label.setText(text)
