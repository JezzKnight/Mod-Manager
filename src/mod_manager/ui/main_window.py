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

from ..config.constants import ARCHIVE_FILTER, CHAR_AVATAR_SIZE, EDITOR_AVATAR_SIZE, IMAGE_FILTER
from ..config.settings import ConfigService
from ..models.character import Character
from ..models.mod_entry import ModEntry
from ..services.character_service import CharacterService
from ..services.mod_service import ModService
from ..utils.filesystem import is_dir, parse_character_list
from ..utils.paths import base_dir, ensure_app_directories, window_icon_path
from .pages.editor_page import EditorPage
from .pages.home_page import HomePage
from .styles import DELETE_BUTTON_STYLE, char_button_style
from .widgets.mod_card import ModCard

MOD_GRID_COLS = 4


class ModManagerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        self.home_builder = HomePage()
        self.editor_builder = EditorPage()

        self.config_service = ConfigService()
        self.character_service = CharacterService()
        self.mod_service = ModService()

        self.main_folder = ""
        self.characters: list[Character] = []
        self.selected_character_name: str | None = None

        self._setup_ui()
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

    # ------------------------------------------------------------------
    # UI setup
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        from ..config.constants import APP_TITLE

        self.setWindowTitle(APP_TITLE)
        self.resize(1600, 900)
        self.setMinimumSize(900, 600)

        from PySide6.QtWidgets import QStackedWidget

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home_page = self.home_builder.build()
        self.editor_page = self.editor_builder.build()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.editor_page)

    def apply_window_icon(self) -> None:
        path = window_icon_path()
        if os.path.isfile(path):
            self.setWindowIcon(QIcon(path))

    # ------------------------------------------------------------------
    # Signal wiring
    # ------------------------------------------------------------------

    def connect_signals(self) -> None:
        hb = self.home_builder
        eb = self.editor_builder

        hb.choose_folder_button.clicked.connect(self.choose_main_folder)
        hb.edit_characters_button.clicked.connect(self.show_editor)
        hb.add_mod_button.clicked.connect(self.add_mod_files)
        hb.refresh_button.clicked.connect(self.refresh_all)
        eb.back_button.clicked.connect(self.show_home)
        eb.new_character_button.clicked.connect(self.new_character)
        eb.import_json_button.clicked.connect(self.import_characters_json)
        eb.import_avatar_button.clicked.connect(self.import_character_avatar)

    # ------------------------------------------------------------------
    # Main folder
    # ------------------------------------------------------------------

    def update_main_folder_label(self) -> None:
        label = self.home_builder.path_label
        if not self.main_folder:
            label.setText("No main folder selected")
            label.setStyleSheet("color: #cfd8dc;")
        elif not is_dir(self.main_folder):
            label.setText(f"Main folder not found: {self.main_folder}")
            label.setStyleSheet("color: #ff8a80;")
        else:
            label.setText(self.main_folder)
            label.setStyleSheet("color: #ffffff;")

    def choose_main_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择模组主文件夹", self.main_folder or base_dir())
        if not path:
            return
        self.main_folder = os.path.normpath(path)
        self.config_service.save_main_folder(self.main_folder)
        self.scan_characters()

    # ------------------------------------------------------------------
    # Character scanning and bar
    # ------------------------------------------------------------------

    def scan_characters(self) -> None:
        self.update_main_folder_label()
        if not self.main_folder or not is_dir(self.main_folder):
            self.characters = []
            self.selected_character_name = None
            self.rebuild_character_bar()
            self.rebuild_mod_grid()
            self.set_status("Please choose a main folder.")
            return

        self.characters = self.character_service.list_characters(self.main_folder)
        if self.selected_character_name not in {c.name for c in self.characters}:
            self.selected_character_name = self.characters[0].name if self.characters else None
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    def rebuild_character_bar(self) -> None:
        char_layout = self.home_builder.char_layout
        while char_layout.count():
            item = char_layout.takeAt(0)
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

            button.setStyleSheet(char_button_style(character.name == self.selected_character_name))
            char_layout.addWidget(button)

        char_layout.addStretch()

    def select_character(self, name: str) -> None:
        if self.selected_character_name == name:
            return
        self.selected_character_name = name
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    # ------------------------------------------------------------------
    # Mod grid
    # ------------------------------------------------------------------

    def clear_mod_grid(self) -> None:
        mod_grid = self.home_builder.mod_grid
        while mod_grid.count():
            item = mod_grid.takeAt(0)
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
        mod_grid = self.home_builder.mod_grid
        if not mods:
            empty = QLabel("该角色下暂无模组文件夹")
            empty.setStyleSheet("background: #ffffff; color: #666666;")
            mod_grid.addWidget(empty, 0, 0)
            mod_grid.setRowStretch(1, 1)
            mod_grid.setColumnStretch(1, 1)
            self.set_status(f"{character.name}: 0 mods.")
            return

        cols = MOD_GRID_COLS
        for index, mod in enumerate(mods):
            row, col = divmod(index, cols)
            card = ModCard(mod)
            card.toggled.connect(self.toggle_mod)
            mod_grid.addWidget(card, row, col, Qt.AlignTop)

        rows = (len(mods) + cols - 1) // cols
        mod_grid.setRowStretch(rows, 1)
        mod_grid.setColumnStretch(cols, 1)
        self.set_status(f"{character.name}: {len(mods)} mods.")

    def toggle_mod(self, mod: ModEntry) -> None:
        try:
            self.mod_service.toggle_mod(mod)
        except OSError as exc:
            QMessageBox.critical(self, "Rename failed", str(exc))
            return
        self.rebuild_mod_grid()
        self.set_status("Updated.")

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def show_editor(self) -> None:
        self.refresh_character_table()
        self.stack.setCurrentWidget(self.editor_page)

    def show_home(self) -> None:
        self.stack.setCurrentWidget(self.home_page)
        self.scan_characters()

    # ------------------------------------------------------------------
    # Editor page
    # ------------------------------------------------------------------

    def refresh_character_table(self) -> None:
        if self.main_folder and is_dir(self.main_folder):
            self.characters = self.character_service.list_characters(self.main_folder)
        else:
            self.characters = []

        table = self.editor_builder.character_table
        table.setRowCount(len(self.characters))
        for row, character in enumerate(self.characters):
            table.setRowHeight(row, 72)

            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            pix = QPixmap(character.icon_path)
            if not pix.isNull():
                image_label.setPixmap(pix.scaled(EDITOR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                image_label.setText("-")
            table.setCellWidget(row, 0, image_label)

            table.setItem(row, 1, QTableWidgetItem(character.name))
            table.setItem(row, 2, QTableWidgetItem(""))

            delete_btn = QPushButton("Delete File")
            delete_btn.setStyleSheet(DELETE_BUTTON_STYLE)
            delete_btn.clicked.connect(lambda _checked=False, c=character: self.delete_character_file(c))
            table.setCellWidget(row, 3, delete_btn)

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
            character = self.character_service.create_character(self.main_folder, name)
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
            self.character_service.delete_character(character)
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
            result = self.character_service.import_characters_from_json(self.main_folder, path)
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
            self.character_service.import_avatar(character, path)
        except (ValueError, OSError) as exc:
            QMessageBox.critical(self, "导入失败", str(exc))
            return
        self.scan_characters()
        self.refresh_character_table()
        self.set_status("Avatar imported.")

    # ------------------------------------------------------------------
    # Mod import
    # ------------------------------------------------------------------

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
        self.home_builder.status_label.setText(text)
