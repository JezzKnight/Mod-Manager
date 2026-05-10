# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os
import shutil
import sys
from typing import Optional

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QToolButton,
    QFileDialog,
    QInputDialog,
    QVBoxLayout,
)

from mod_manager_pyside6_ui import ModManagerUi


DISABLED_PREFIX = "DISABLED "
PREVIEW_NAMES = (
    "preview.png", "preview.jpg", "preview.jpeg",
    "thumb.png", "thumb.jpg",
    "cover.png", "cover.jpg",
    "icon.png", "icon.jpg",
)
THUMB_SIZE = QSize(280, 210)
CHAR_AVATAR_SIZE = QSize(150, 120)
EDITOR_AVATAR_SIZE = QSize(64, 56)
CHAR_ICON_REL = ("Resource", "icon")


def safe_listdir(path: str) -> list[str]:
    try:
        return sorted(os.listdir(path), key=lambda s: s.lower())
    except OSError:
        return []


def is_dir(path: str) -> bool:
    try:
        return os.path.isdir(path)
    except OSError:
        return False


def get_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def character_icon_path(character_name: str) -> str:
    return os.path.join(get_base_dir(), *CHAR_ICON_REL, f"{character_name}.png")


def find_preview_image(mod_folder: str) -> Optional[str]:
    names_lower = {n.lower(): n for n in safe_listdir(mod_folder)}
    for want in PREVIEW_NAMES:
        if want in names_lower:
            path = os.path.join(mod_folder, names_lower[want])
            if os.path.isfile(path):
                return path

    exts = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
    for name in sorted(names_lower.values(), key=str.lower):
        path = os.path.join(mod_folder, name)
        if any(name.lower().endswith(ext) for ext in exts) and os.path.isfile(path):
            return path
    return None


def is_mod_disabled(folder_name: str) -> bool:
    return folder_name.startswith(DISABLED_PREFIX)


def toggle_mod_name(folder_name: str) -> str:
    if is_mod_disabled(folder_name):
        return folder_name[len(DISABLED_PREFIX):]
    return DISABLED_PREFIX + folder_name


def display_mod_name(folder_name: str) -> str:
    if is_mod_disabled(folder_name):
        return folder_name[len(DISABLED_PREFIX):]
    return folder_name


class ModCard(QFrame):
    def __init__(self, app: "ModManagerWindow", char_path: str, folder_name: str) -> None:
        super().__init__()
        self.app = app
        self.char_path = char_path
        self.folder_name = folder_name

        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(320, 330)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.preview_label = QLabel()
        self.preview_label.setFixedSize(THUMB_SIZE)
        self.preview_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.preview_label, alignment=Qt.AlignCenter)

        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setFixedHeight(50)
        layout.addWidget(self.name_label)

        self.state_label = QLabel()
        self.state_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.state_label)

        self.refresh()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.toggle()
        super().mousePressEvent(event)

    def refresh(self) -> None:
        disabled = is_mod_disabled(self.folder_name)
        bg = "#2a2a2a" if disabled else "#f0f0f0"
        fg = "#999999" if disabled else "#333333"
        state_fg = "#c62828" if disabled else "#2e7d32"
        self.setStyleSheet(
            f"""
            ModCard {{
                background: {bg};
                border: 2px solid #b0b0b0;
            }}
            QLabel {{
                background: {bg};
                color: {fg};
            }}
            """
        )

        preview = find_preview_image(os.path.join(self.char_path, self.folder_name))
        pix = QPixmap(preview) if preview else QPixmap()
        if not pix.isNull():
            self.preview_label.setPixmap(pix.scaled(THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.preview_label.setText("")
        else:
            self.preview_label.setPixmap(QPixmap())
            self.preview_label.setText("No Preview")

        self.name_label.setText(display_mod_name(self.folder_name))
        self.state_label.setText("Disabled" if disabled else "Enabled")
        self.state_label.setStyleSheet(f"color: {state_fg}; background: {bg};")

    def toggle(self) -> None:
        old_path = os.path.join(self.char_path, self.folder_name)
        new_name = toggle_mod_name(self.folder_name)
        new_path = os.path.join(self.char_path, new_name)
        try:
            os.rename(old_path, new_path)
        except OSError as exc:
            QMessageBox.critical(self, "Rename failed", str(exc))
            return

        self.folder_name = new_name
        self.refresh()
        self.app.set_status("Updated.")


class ModManagerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ui = ModManagerUi()
        self.ui.setup_ui(self)

        self.main_folder = ""
        self.characters: list[str] = []
        self.selected_character: Optional[str] = None

        self.ensure_directories()
        self.load_config()
        self.apply_window_icon()
        self.connect_signals()
        self.update_main_folder_label()
        self.scan_characters()

    def connect_signals(self) -> None:
        self.ui.choose_folder_button.clicked.connect(self.choose_main_folder)
        self.ui.edit_characters_button.clicked.connect(self.show_editor)
        self.ui.add_mod_button.clicked.connect(self.add_mod_files)
        self.ui.refresh_button.clicked.connect(self.refresh_all)
        self.ui.back_button.clicked.connect(self.show_home)
        self.ui.new_character_button.clicked.connect(self.new_character)
        self.ui.import_json_button.clicked.connect(self.import_characters_json)
        self.ui.import_avatar_button.clicked.connect(self.import_character_avatar)

    def ensure_directories(self) -> None:
        os.makedirs(os.path.join(get_base_dir(), *CHAR_ICON_REL), exist_ok=True)
        os.makedirs(os.path.join(get_base_dir(), "assets"), exist_ok=True)

    def apply_window_icon(self) -> None:
        icon_path = os.path.join(get_base_dir(), "assets", "favicon.ico")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

    def config_path(self) -> str:
        return os.path.join(get_base_dir(), "mod_manager_config.json")

    def load_config(self) -> None:
        path = self.config_path()
        if not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            raw = (data.get("main_folder") or "").strip()
            self.main_folder = os.path.normpath(raw) if raw else ""
        except (json.JSONDecodeError, OSError):
            self.main_folder = ""

    def save_config(self) -> None:
        try:
            with open(self.config_path(), "w", encoding="utf-8") as file:
                json.dump({"main_folder": self.main_folder}, file, ensure_ascii=False, indent=2)
        except OSError:
            pass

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

    def character_path(self, name: str) -> str:
        return os.path.join(self.main_folder, name)

    def choose_main_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择模组主文件夹", self.main_folder or get_base_dir())
        if not path:
            return
        self.main_folder = os.path.normpath(path)
        self.save_config()
        self.scan_characters()

    def scan_characters(self) -> None:
        self.update_main_folder_label()
        if not self.main_folder or not is_dir(self.main_folder):
            self.characters = []
            self.selected_character = None
            self.rebuild_character_bar()
            self.rebuild_mod_grid()
            self.set_status("Please choose a main folder.")
            return

        self.characters = [n for n in safe_listdir(self.main_folder) if is_dir(self.character_path(n))]
        if self.selected_character not in self.characters:
            self.selected_character = self.characters[0] if self.characters else None
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    def rebuild_character_bar(self) -> None:
        while self.ui.char_layout.count():
            item = self.ui.char_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for name in self.characters:
            button = QToolButton()
            button.setCursor(Qt.PointingHandCursor)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setText(name)
            button.setFixedSize(180, 138)
            button.clicked.connect(lambda _checked=False, n=name: self.select_character(n))

            pix = QPixmap(character_icon_path(name))
            if not pix.isNull():
                button.setIcon(QIcon(pix.scaled(CHAR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
                button.setIconSize(CHAR_AVATAR_SIZE)

            if name == self.selected_character:
                button.setStyleSheet("QToolButton { background: #3d7dbe; color: #ffffff; border: 2px inset #2f5f91; }")
            else:
                button.setStyleSheet("QToolButton { background: #e8e8e8; color: #222222; border: 2px outset #bdbdbd; }")
            self.ui.char_layout.addWidget(button)

        self.ui.char_layout.addStretch()

    def select_character(self, name: str) -> None:
        if self.selected_character == name:
            return
        self.selected_character = name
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
        if not self.selected_character:
            self.set_status("No characters.")
            return
        char_path = self.character_path(self.selected_character)
        if not is_dir(char_path):
            self.set_status("Character folder does not exist.")
            return

        entries = [n for n in safe_listdir(char_path) if is_dir(os.path.join(char_path, n))]
        if not entries:
            empty = QLabel("该角色下暂无模组文件夹")
            empty.setStyleSheet("background: #ffffff; color: #666666;")
            self.ui.mod_grid.addWidget(empty, 0, 0)
            self.ui.mod_grid.setRowStretch(1, 1)
            self.ui.mod_grid.setColumnStretch(1, 1)
            self.set_status(f"{self.selected_character}: 0 mods.")
            return

        cols = 4
        for index, folder_name in enumerate(entries):
            row, col = divmod(index, cols)
            self.ui.mod_grid.addWidget(ModCard(self, char_path, folder_name), row, col, Qt.AlignTop)

        rows = (len(entries) + cols - 1) // cols
        self.ui.mod_grid.setRowStretch(rows, 1)
        self.ui.mod_grid.setColumnStretch(cols, 1)
        self.set_status(f"{self.selected_character}: {len(entries)} mods.")

    def show_editor(self) -> None:
        self.refresh_character_table()
        self.ui.stack.setCurrentWidget(self.ui.editor_page)

    def show_home(self) -> None:
        self.ui.stack.setCurrentWidget(self.ui.home_page)
        self.scan_characters()

    def refresh_character_table(self) -> None:
        if self.main_folder and is_dir(self.main_folder):
            self.characters = [n for n in safe_listdir(self.main_folder) if is_dir(self.character_path(n))]
        else:
            self.characters = []

        self.ui.character_table.setRowCount(len(self.characters))
        for row, name in enumerate(self.characters):
            self.ui.character_table.setRowHeight(row, 72)

            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            pix = QPixmap(character_icon_path(name))
            if not pix.isNull():
                image_label.setPixmap(pix.scaled(EDITOR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                image_label.setText("-")
            self.ui.character_table.setCellWidget(row, 0, image_label)

            self.ui.character_table.setItem(row, 1, QTableWidgetItem(name))
            self.ui.character_table.setItem(row, 2, QTableWidgetItem(""))

            delete_btn = QPushButton("Delete File")
            delete_btn.setStyleSheet("QPushButton { color: #c62828; border: none; background: transparent; }")
            delete_btn.clicked.connect(lambda _checked=False, n=name: self.delete_character_file(n))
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
        if any(ch in name for ch in r'\/:*?"<>|'):
            QMessageBox.critical(self, "错误", r'名称不能包含 \ / : * ? " < > |')
            return
        path = self.character_path(name)
        if is_dir(path):
            QMessageBox.critical(self, "错误", "该文件夹已存在")
            return
        try:
            os.makedirs(path, exist_ok=True)
        except OSError as exc:
            QMessageBox.critical(self, "创建失败", str(exc))
            return

        self.selected_character = name
        self.scan_characters()
        self.refresh_character_table()

    def delete_character_file(self, name: str) -> None:
        reply = QMessageBox.question(self, "确认", "是否删除当前角色文件")
        if reply != QMessageBox.Yes:
            return
        try:
            shutil.rmtree(self.character_path(name))
        except OSError as exc:
            QMessageBox.critical(self, "删除失败", str(exc))
            return
        if self.selected_character == name:
            self.selected_character = None
        self.scan_characters()
        self.refresh_character_table()

    def import_characters_json(self) -> None:
        if not self.main_folder:
            QMessageBox.warning(self, "提示", "请先选择主文件夹")
            return
        path, _ = QFileDialog.getOpenFileName(self, "选择角色清单 JSON", get_base_dir(), "JSON (*.json);;All files (*.*)")
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as file:
                raw = json.load(file)
        except (json.JSONDecodeError, OSError) as exc:
            QMessageBox.critical(self, "读取失败", str(exc))
            return

        names = self.parse_character_list(raw)
        if not names:
            QMessageBox.warning(self, "提示", 'JSON 中未找到角色列表，支持根数组或 {"characters": [...]}')
            return

        created = 0
        for name in names:
            if any(ch in name for ch in r'\/:*?"<>|'):
                continue
            path = self.character_path(name)
            if not is_dir(path):
                try:
                    os.makedirs(path, exist_ok=True)
                    created += 1
                except OSError:
                    pass

        self.scan_characters()
        self.refresh_character_table()
        QMessageBox.information(self, "导入完成", f"共处理 {len(names)} 个名称，新建文件夹 {created} 个")

    def parse_character_list(self, data) -> list[str]:
        if isinstance(data, list):
            return [str(item).strip() for item in data if str(item).strip()]
        if isinstance(data, dict) and "characters" in data:
            return self.parse_character_list(data["characters"])
        return []

    def import_character_avatar(self) -> None:
        if not self.selected_character:
            QMessageBox.information(self, "提示", "请先选择一个角色")
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择角色头像",
            get_base_dir(),
            "Image files (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;All files (*.*)",
        )
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            QMessageBox.critical(self, "导入失败", "无法读取该图片")
            return
        dest = character_icon_path(self.selected_character)
        if not pix.save(dest, "PNG"):
            QMessageBox.critical(self, "导入失败", "无法保存头像")
            return
        self.scan_characters()
        self.refresh_character_table()
        self.set_status("Avatar imported.")

    def unique_dest_path(self, folder: str, filename: str) -> str:
        base, ext = os.path.splitext(filename)
        candidate = os.path.join(folder, filename)
        index = 1
        while os.path.exists(candidate):
            candidate = os.path.join(folder, f"{base} ({index}){ext}")
            index += 1
        return candidate

    def add_mod_files(self) -> None:
        if not self.selected_character:
            QMessageBox.information(self, "提示", "请先选择一个角色")
            return
        char_path = self.character_path(self.selected_character)
        if not is_dir(char_path):
            QMessageBox.critical(self, "导入失败", "当前角色文件夹不存在")
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "选择 MOD 文件",
            get_base_dir(),
            "Archive files (*.zip *.rar *.7z *.tar *.gz);;All files (*.*)",
        )
        if not paths:
            return

        copied = 0
        errors = []
        for src in paths:
            try:
                shutil.copy2(src, self.unique_dest_path(char_path, os.path.basename(src)))
                copied += 1
            except OSError as exc:
                errors.append(f"{os.path.basename(src)}: {exc}")

        if errors:
            QMessageBox.warning(self, "部分导入失败", "\n".join(errors[:6]))
        self.set_status(f"Imported {copied} mod file(s).")

    def refresh_all(self) -> None:
        self.scan_characters()
        self.set_status("Refreshed.")

    def set_status(self, text: str) -> None:
        self.ui.status_label.setText(text)


def main() -> None:
    app = QApplication(sys.argv)
    window = ModManagerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
