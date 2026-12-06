from __future__ import annotations

import json
import os
import shutil

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import Dialog, FluentIcon, FluentWindow, InfoBar, InfoBarPosition, LineEdit, MessageBoxBase, NavigationItemPosition, PushButton, SubtitleLabel, SwitchButton

from ..config.constants import ARCHIVE_FILTER, EDITOR_AVATAR_SIZE, GAME_NAMES, IMAGE_FILTER, REFRESH_POLL_MS
from ..config.settings import ConfigService
from ..models.character import Character
from ..models.mod_entry import ModEntry
from ..services.character_service import CharacterService
from ..services.mod_service import ModService
from ..services.refresh_service import RefreshService
from ..utils.filesystem import is_dir, parse_character_list
from ..utils.ini_parser import _human_to_raw, update_key_in_ini
from ..utils.paths import base_dir, ensure_app_directories, window_icon_path
from .pages.editor_page import EditorPage
from .pages.home_page import HomePage
from .pages.repo_page import RepositoryPage
from .pages.settings_page import SettingsPage
from .widgets.mod_viewer import ModViewer
from .workers import ExtractWorker, ModImportWorker


class _NewCharacterDialog(MessageBoxBase):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._title_label = SubtitleLabel("新建角色", self.widget)
        self.viewLayout.addWidget(self._title_label)
        self.name_edit = LineEdit(self.widget)
        self.name_edit.setPlaceholderText("角色文件夹名称")
        self.name_edit.setClearButtonEnabled(True)
        self.viewLayout.addWidget(self.name_edit)
        self.yesButton.setText("创建")
        self.cancelButton.setText("取消")
        self.widget.setMinimumWidth(360)


class _RenameDialog(MessageBoxBase):
    def __init__(self, old_name: str, parent=None) -> None:
        super().__init__(parent)
        self._title_label = SubtitleLabel(f"重命名: {old_name}", self.widget)
        self.viewLayout.addWidget(self._title_label)
        self.name_edit = LineEdit(self.widget)
        self.name_edit.setText(old_name)
        self.name_edit.setClearButtonEnabled(True)
        self.viewLayout.addWidget(self.name_edit)
        self.yesButton.setText("确认")
        self.cancelButton.setText("取消")
        self.widget.setMinimumWidth(360)


class ModManagerWindow(FluentWindow):
    def __init__(self) -> None:
        super().__init__()

        self.config_service = ConfigService()
        self.character_service = CharacterService()
        self.mod_service = ModService()
        self.refresh_service = RefreshService()

        self.active_game = self.config_service.load_active_game()
        enabled = self.config_service.load_game_enabled()
        if not enabled.get(self.active_game, True):
            self.active_game = next((n for n in GAME_NAMES if enabled.get(n, True)), GAME_NAMES[0])
            self.config_service.save_active_game(self.active_game)
        self.editor_active_game = self.active_game
        self.characters: list[Character] = []
        self.selected_character_name: str | None = None

        self._setup_pages()
        self._setup_navigation()
        ensure_app_directories()
        self.apply_window_icon()
        self.home_page.set_games(self.enabled_games)
        self.editor_page.set_games(self.enabled_games)
        self.home_page.set_active_game(self.active_game)
        self.editor_page.set_active_game(self.editor_active_game)
        self.connect_signals()
        self._load_auto_refresh()
        # Cheap 300 ms poll: does nothing at all until a refresh is queued
        self._auto_refresh_timer = QTimer(self)
        self._auto_refresh_timer.setInterval(REFRESH_POLL_MS)
        self._auto_refresh_timer.timeout.connect(self._poll_auto_refresh)
        self._auto_refresh_timer.start()
        self.scan_characters()

    @property
    def selected_character(self) -> Character | None:
        for character in self.characters:
            if character.name == self.selected_character_name:
                return character
        return None

    @property
    def main_folder(self) -> str:
        return self.config_service.get_game_folder(self.active_game)

    @property
    def editor_folder(self) -> str:
        return self.config_service.get_game_folder(self.editor_active_game)

    # ------------------------------------------------------------------
    # UI setup
    # ------------------------------------------------------------------

    def _setup_pages(self) -> None:
        self.home_page = HomePage()
        self.home_page.setObjectName("homePage")
        self.editor_page = EditorPage()
        self.editor_page.setObjectName("editorPage")
        self.repo_page = RepositoryPage()
        self.repo_page.setObjectName("repoPage")
        self.settings_page = SettingsPage()
        self.settings_page.setObjectName("settingsPage")

    def _setup_navigation(self) -> None:
        from ..config.constants import APP_TITLE

        self.setWindowTitle(APP_TITLE)
        self.resize(1400, 900)
        self.setMinimumSize(900, 600)

        self.addSubInterface(self.home_page, FluentIcon.HOME, "MOD", NavigationItemPosition.TOP)
        self.addSubInterface(self.editor_page, FluentIcon.EDIT, "Characters", NavigationItemPosition.TOP)
        self.addSubInterface(self.repo_page, FluentIcon.FOLDER, "Repository", NavigationItemPosition.TOP)
        self.addSubInterface(self.settings_page, FluentIcon.SETTING, "Settings", NavigationItemPosition.BOTTOM)

    def apply_window_icon(self) -> None:
        path = window_icon_path()
        if os.path.isfile(path):
            self.setWindowIcon(QIcon(path))

    # ------------------------------------------------------------------
    # Signal wiring
    # ------------------------------------------------------------------

    def connect_signals(self) -> None:
        hb = self.home_page
        eb = self.editor_page
        sb = self.settings_page

        self.stackedWidget.currentChanged.connect(self._on_page_changed)

        hb.mod_viewer.grid_mod_clicked.connect(self._toggle_mod)
        hb.mod_viewer.add_mod_clicked.connect(self.add_mod_files)
        hb.mod_viewer.refresh_clicked.connect(self.refresh_all)
        hb.mod_viewer.delete_mod_requested.connect(self._delete_enabled_mod)
        hb.mod_viewer.shortcut_edit_requested.connect(self._edit_shortcut_key)
        hb.mod_viewer.preview_import_requested.connect(self._show_preview_import)
        hb.mod_viewer.archive_dropped.connect(self._on_archive_dropped)
        hb.mod_viewer.open_folder_requested.connect(self._open_mod_folder)
        hb.game_selected.connect(self._switch_game)
        hb.pin_switch.checkedChanged.connect(self._toggle_pin)
        eb.game_selected.connect(self._switch_editor_game)
        eb.new_character_button.clicked.connect(self.new_character)
        eb.import_json_button.clicked.connect(self.import_characters_json)

        sb.folder_choose_requested.connect(self._choose_game_folder)
        sb.repo_folder_requested.connect(self._choose_repo_folder)
        sb.game_enabled_changed.connect(self._on_game_enabled_toggled)
        sb.auto_refresh_changed.connect(self._on_auto_refresh_changed)
        self.repo_page.extract_requested.connect(self._extract_repo_file)

    # ------------------------------------------------------------------
    # Page navigation
    # ------------------------------------------------------------------

    def _on_page_changed(self, index: int) -> None:
        widget = self.stackedWidget.widget(index)
        if widget is self.home_page:
            self.rebuild_mod_grid()
        elif widget is self.editor_page:
            self.refresh_character_table()
        elif widget is self.repo_page:
            self._refresh_repo_page()
        elif widget is self.settings_page:
            self._refresh_settings_paths()

    def _toggle_pin(self, checked: bool) -> None:
        handle = self.windowHandle()
        if handle is None:
            return
        if checked:
            handle.setFlags(handle.flags() | Qt.WindowStaysOnTopHint)
        else:
            handle.setFlags(handle.flags() & ~Qt.WindowStaysOnTopHint)

    # ------------------------------------------------------------------
    # Auto refresh (make 3DMigoto rescan after a MOD folder rename)
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # "Immediate refresh" hands the foreground back here afterwards
        self.refresh_service.set_owner_window(int(self.winId()))

    def _load_auto_refresh(self) -> None:
        cfg = self.config_service.load_auto_refresh()
        self.refresh_service.configure(**cfg)
        self.settings_page.set_auto_refresh(cfg)

    def _on_auto_refresh_changed(self, key: str, value: bool) -> None:
        self.config_service.save_auto_refresh(**{key: value})
        self._load_auto_refresh()

    def _poll_auto_refresh(self) -> None:
        if self.refresh_service.poll():
            self.set_status("已发送刷新键，游戏将重新加载 MOD")

    def _switch_game(self, game_name: str) -> None:
        if self.active_game == game_name:
            return
        self.active_game = game_name
        self.config_service.save_active_game(game_name)
        self.home_page.set_active_game(game_name)
        self.scan_characters()

    def _switch_editor_game(self, game_name: str) -> None:
        if self.editor_active_game == game_name:
            return
        self.editor_active_game = game_name
        self.editor_page.set_active_game(game_name)
        self.refresh_character_table()

    # ------------------------------------------------------------------
    # Settings page
    # ------------------------------------------------------------------

    def _refresh_settings_paths(self) -> None:
        games = self.config_service.load_games()
        for name in self.settings_page.folder_cards:
            self.settings_page.set_path(name, games.get(name, ""))
        self.settings_page.set_repo_path(self.config_service.load_repo_folder())
        enabled = self.config_service.load_game_enabled()
        for name in GAME_NAMES:
            self.settings_page.set_game_enabled(name, enabled.get(name, True))

    def _on_game_enabled_toggled(self, game_name: str, enabled: bool) -> None:
        self.config_service.save_game_enabled(game_name, enabled)
        self._rebuild_game_selectors()
        if not enabled:
            if game_name == self.active_game:
                new_game = self.enabled_games[0] if self.enabled_games else GAME_NAMES[0]
                self._switch_game(new_game)
            if game_name == self.editor_active_game:
                new_game = self.enabled_games[0] if self.enabled_games else GAME_NAMES[0]
                self._switch_editor_game(new_game)

    @property
    def enabled_games(self) -> tuple[str, ...]:
        enabled = self.config_service.load_game_enabled()
        return tuple(name for name in GAME_NAMES if enabled.get(name, True))

    def _rebuild_game_selectors(self) -> None:
        self.home_page.set_games(self.enabled_games)
        self.home_page.set_active_game(self.active_game)
        self.editor_page.set_games(self.enabled_games)
        self.editor_page.set_active_game(self.editor_active_game)

    def _choose_repo_folder(self) -> None:
        current = self.config_service.load_repo_folder()
        path = QFileDialog.getExistingDirectory(self, "选择仓库文件夹", current or base_dir())
        if not path:
            return
        path = os.path.normpath(path)
        self.config_service.save_repo_folder(path)
        self.settings_page.set_repo_path(path)

    def _refresh_repo_page(self) -> None:
        folder = self.config_service.load_repo_folder()
        self.repo_page.load_folder(folder)

    def _extract_repo_file(self, paths: list) -> None:
        self._extract_worker = ExtractWorker(paths)
        self._extract_worker.progress.connect(
            lambda msg: InfoBar.success(title="解压完成", content=msg, parent=self, duration=3000)
        )
        self._extract_worker.error.connect(
            lambda msg: InfoBar.warning(title="解压失败", content=msg, parent=self, duration=5000)
        )
        self._extract_worker.finished.connect(self._refresh_repo_page)
        self._extract_worker.start()

    def _choose_game_folder(self, game_name: str) -> None:
        current = self.config_service.get_game_folder(game_name)
        path = QFileDialog.getExistingDirectory(self, f"选择 {game_name} 主文件夹", current or base_dir())
        if not path:
            return
        path = os.path.normpath(path)
        self.config_service.save_game_folder(game_name, path)
        self._refresh_settings_paths()
        if game_name == self.active_game:
            self.scan_characters()

    # ------------------------------------------------------------------
    # Character scanning and bar
    # ------------------------------------------------------------------

    def scan_characters(self) -> None:
        if not self.main_folder or not is_dir(self.main_folder):
            self.characters = []
            self.selected_character_name = None
            self.rebuild_character_bar()
            self.rebuild_mod_grid()
            self.set_status("Please choose a main folder.")
            return

        hidden = self.config_service.load_hidden_characters(self.active_game)
        self.characters = [
            c for c in self.character_service.list_characters(self.main_folder, self.active_game)
            if c.name not in hidden
        ]
        if self.selected_character_name not in {c.name for c in self.characters}:
            self.selected_character_name = self.characters[0].name if self.characters else None
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    def rebuild_character_bar(self) -> None:
        char_layout = self.home_page.char_layout
        while char_layout.count():
            item = char_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for character in self.characters:
            card = QFrame()
            card.setFixedSize(72, 72)
            card.setCursor(Qt.PointingHandCursor)
            card.setStyleSheet(
                f"QFrame {{ border: 2px solid {'#0078d4' if character.name == self.selected_character_name else '#d0d0d0'};"
                f" border-radius: 6px; background: transparent; }}"
            )
            card.mousePressEvent = (
                lambda e, name=character.name: self.select_character(name)
                if e.button() == Qt.LeftButton else None
            )

            avatar = QLabel(card)
            avatar.setAlignment(Qt.AlignCenter)
            avatar.setFixedSize(70, 70)
            pix = QPixmap(character.icon_path)
            if not pix.isNull():
                avatar.setPixmap(pix.scaled(56, 56, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                avatar.setText(character.name[0])
            from qfluentwidgets.common.style_sheet import isDarkTheme
            color = "#ffffff" if isDarkTheme() else "#333333"
            avatar.setStyleSheet(f"color: {color}; border: none; background: transparent;")

            char_layout.addWidget(card)

        char_layout.addStretch()

    def select_character(self, name: str) -> None:
        if self.selected_character_name == name:
            return
        self.selected_character_name = name
        self.rebuild_character_bar()
        self.rebuild_mod_grid()

    # ------------------------------------------------------------------
    # Mod viewer
    # ------------------------------------------------------------------

    def rebuild_mod_grid(self) -> None:
        character = self.selected_character
        if character is None:
            self.set_status("No characters.")
            self.home_page.mod_viewer.set_mods([])
            return
        if not is_dir(character.path):
            self.set_status("Character folder does not exist.")
            self.home_page.mod_viewer.set_mods([])
            return

        mods = self.mod_service.list_mods(character)
        self.home_page.mod_viewer.set_mods(mods)
        self.set_status(f"{character.name}: {len(mods)} mods.")

    def _toggle_mod(self, target: ModEntry) -> None:
        character = self.selected_character
        if character is None:
            return
        # Remember index before toggle (sorted by display_name, stable across toggle)
        old_mods = self.mod_service.list_mods(character)
        idx = next((i for i, m in enumerate(old_mods) if m.path == target.path), -1)
        try:
            self.mod_service.toggle_mod(target)
        except OSError as exc:
            InfoBar.error(title="切换失败", content=str(exc), parent=self, duration=5000)
            return
        mods = self.mod_service.list_mods(character)
        if 0 <= idx < len(mods):
            self.home_page.mod_viewer.refresh_one_card(mods, idx)
        else:
            self.home_page.mod_viewer.set_mods(mods)
        # The folder rename only takes effect in-game once 3DMigoto rescans its
        # config, so queue a reload (sent while the game is next in the foreground)
        self.refresh_service.request(self.active_game)

    def _delete_enabled_mod(self) -> None:
        character = self.selected_character
        if character is None:
            return
        mods = self.mod_service.list_mods(character)
        enabled = [m for m in mods if not m.disabled]
        if len(enabled) != 1:
            InfoBar.warning(title="提示", content="请确保有且仅有一个 MOD 启用后再删除", parent=self, duration=3000)
            return
        target = enabled[0]
        title = "删除 MOD"
        content = f"确定要删除 \"{target.display_name}\" 吗？此操作不可撤销。"
        dialog = Dialog(title, content, self)
        if not dialog.exec():
            return
        try:
            self.mod_service.delete_mod(target)
        except OSError as exc:
            InfoBar.error(title="删除失败", content=str(exc), parent=self, duration=5000)
            return
        mods = self.mod_service.list_mods(character)
        self.home_page.mod_viewer.set_mods(mods)
        self.set_status(f"已删除 \"{target.display_name}\"")

    def _show_preview_import(self, mod: ModEntry) -> None:
        from .widgets.mod_viewer import _PreviewImportDialog
        dlg = _PreviewImportDialog(mod, self)
        dlg.confirmed.connect(lambda path: self._do_import_preview(mod, path))
        dlg.show()

    def _do_import_preview(self, mod: ModEntry, src_path: str) -> None:
        import shutil
        dest = os.path.join(mod.path, "preview.png")
        try:
            shutil.copy2(src_path, dest)
        except OSError as exc:
            InfoBar.error(title="导入失败", content=str(exc), parent=self, duration=5000)
            return
        character = self.selected_character
        if character:
            mods = self.mod_service.list_mods(character)
            self.home_page.mod_viewer.set_mods(mods)
        InfoBar.success(title="导入成功", content="预览图已保存为 preview.png", parent=self, duration=3000)

    def _edit_shortcut_key(self, entry) -> None:
        new_human, ok = QInputDialog.getText(
            self, "修改快捷键", f"{entry.label} — 当前键位",
            text=entry.key,
        )
        if not ok or not new_human.strip() or new_human.strip() == entry.key:
            return
        new_raw = _human_to_raw(new_human.strip())
        try:
            update_key_in_ini(entry, new_raw)
        except (OSError, ValueError) as exc:
            InfoBar.error(title="保存失败", content=str(exc), parent=self, duration=5000)
            return
        character = self.selected_character
        if character:
            mods = self.mod_service.list_mods(character)
            self.home_page.mod_viewer.set_mods(mods)
        self.set_status(f"已更新快捷键：{entry.label} → {new_human.strip()}")

    # ------------------------------------------------------------------
    # Editor page
    # ------------------------------------------------------------------

    def refresh_character_table(self) -> None:
        folder = self.editor_folder
        if folder and is_dir(folder):
            self.characters = self.character_service.list_characters(folder, self.editor_active_game)
        else:
            self.characters = []

        table = self.editor_page.character_table
        table.clearContents()
        table.setRowCount(0)
        table.setRowCount(len(self.characters))
        for row, character in enumerate(self.characters):
            table.setRowHeight(row, 72)

            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            pix = QPixmap(character.icon_path)
            if not pix.isNull():
                image_label.setPixmap(pix.scaled(EDITOR_AVATAR_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                from qfluentwidgets.common.style_sheet import isDarkTheme
                color = "#ffffff" if isDarkTheme() else "#333333"
                image_label.setText("-")
                image_label.setStyleSheet(f"color: {color}; border: none; background: transparent;")
            table.setCellWidget(row, 0, image_label)

            table.setItem(row, 1, QTableWidgetItem(character.name))

            mod_count = len(self.mod_service.list_mods(character))
            count_item = QTableWidgetItem(str(mod_count))
            count_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(row, 2, count_item)

            hidden_set = self.config_service.load_hidden_characters(self.editor_active_game)
            show_switch = SwitchButton()
            show_switch.setChecked(character.name not in hidden_set)
            show_switch.checkedChanged.connect(
                lambda checked, c=character: self._toggle_character_visibility(c, not checked)
            )
            switch_widget = QWidget()
            switch_layout = QHBoxLayout(switch_widget)
            switch_layout.setContentsMargins(0, 0, 0, 0)
            switch_layout.setAlignment(Qt.AlignCenter)
            switch_layout.addWidget(show_switch)
            table.setCellWidget(row, 3, switch_widget)

            actions = QWidget()
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(4, 0, 4, 0)
            actions_layout.setSpacing(6)
            actions_layout.setAlignment(Qt.AlignVCenter)

            rename_btn = PushButton(FluentIcon.EDIT, "Rename")
            rename_btn.clicked.connect(lambda _checked=False, c=character: self.rename_character(c))
            actions_layout.addWidget(rename_btn)

            import_btn = PushButton(FluentIcon.PHOTO, "Import")
            import_btn.clicked.connect(lambda _checked=False, c=character: self.import_avatar_for(c))
            actions_layout.addWidget(import_btn)

            delete_btn = PushButton(FluentIcon.DELETE, "Delete")
            delete_btn.clicked.connect(lambda _checked=False, c=character: self.delete_character_file(c))
            actions_layout.addWidget(delete_btn)

            table.setCellWidget(row, 4, actions)

    def new_character(self) -> None:
        folder = self.editor_folder
        if not folder:
            InfoBar.warning(title="提示", content="请先选择主文件夹", parent=self, duration=3000)
            return

        dialog = _NewCharacterDialog(self)
        if not dialog.exec():
            return
        name = dialog.name_edit.text().strip()
        if not name:
            return
        try:
            character = self.character_service.create_character(folder, name, self.editor_active_game)
        except (ValueError, FileExistsError, OSError) as exc:
            InfoBar.error(title="创建失败", content=str(exc), parent=self, duration=5000)
            return

        self.selected_character_name = character.name
        self.scan_characters()
        self.refresh_character_table()

    def delete_character_file(self, character: Character) -> None:
        dialog = Dialog("确认", "是否删除当前角色文件", self)
        if not dialog.exec():
            return
        try:
            self.character_service.delete_character(character)
        except OSError as exc:
            InfoBar.error(title="删除失败", content=str(exc), parent=self, duration=5000)
            return
        if self.selected_character_name == character.name:
            self.selected_character_name = None
        self.scan_characters()
        self.refresh_character_table()

    def rename_character(self, character: Character) -> None:
        dialog = _RenameDialog(character.name, self)
        if not dialog.exec():
            return
        new_name = dialog.name_edit.text().strip()
        if not new_name or new_name == character.name:
            return
        try:
            updated = self.character_service.rename_character(character, new_name, self.editor_active_game)
        except (ValueError, FileExistsError, OSError) as exc:
            InfoBar.error(title="重命名失败", content=str(exc), parent=self, duration=5000)
            return
        if self.selected_character_name == character.name:
            self.selected_character_name = updated.name
        self.characters = [updated if c.name == character.name else c for c in self.characters]
        self.scan_characters()
        self.refresh_character_table()

    def import_characters_json(self) -> None:
        folder = self.editor_folder
        if not folder:
            InfoBar.warning(title="提示", content="请先选择主文件夹", parent=self, duration=3000)
            return
        path, _ = QFileDialog.getOpenFileName(self, "选择角色清单 JSON", base_dir(), "JSON (*.json);;All files (*.*)")
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as file:
                raw = json.load(file)
            if not parse_character_list(raw):
                InfoBar.warning(title="提示", content='JSON 中未找到角色列表，支持根数组或 {"characters": [...]}', parent=self, duration=3000)
                return
            result = self.character_service.import_characters_from_json(folder, path)
        except (json.JSONDecodeError, OSError) as exc:
            InfoBar.error(title="读取失败", content=str(exc), parent=self, duration=5000)
            return

        self.scan_characters()
        self.refresh_character_table()
        InfoBar.success(title="导入完成", content=f"共处理 {result.total} 个名称，新建文件夹 {result.created} 个", parent=self, duration=5000)

    def import_avatar_for(self, character: Character) -> None:
        path, _ = QFileDialog.getOpenFileName(self, f"选择 {character.name} 头像", base_dir(), IMAGE_FILTER)
        if not path:
            return
        try:
            self.character_service.import_avatar(character, path)
        except (ValueError, OSError) as exc:
            InfoBar.error(title="导入失败", content=str(exc), parent=self, duration=5000)
            return
        self.scan_characters()
        self.refresh_character_table()
        self.set_status(f"{character.name} 头像已更新.")

    # ------------------------------------------------------------------
    # Mod import
    # ------------------------------------------------------------------

    def add_mod_files(self) -> None:
        character = self.selected_character
        if character is None:
            InfoBar.info(title="提示", content="请先选择一个角色", parent=self, duration=3000)
            return
        paths, _ = QFileDialog.getOpenFileNames(self, "选择 MOD 文件", base_dir(), ARCHIVE_FILTER)
        if not paths:
            return
        self._start_mod_import(character, paths)

    def _on_archive_dropped(self, paths) -> None:
        character = self.selected_character
        if character is None:
            InfoBar.info(title="提示", content="请先选择一个角色", parent=self, duration=3000)
            return
        self._start_mod_import(character, paths)

    def _start_mod_import(self, character, paths) -> None:
        if not paths:
            return
        if getattr(self, "_mod_import_worker", None) is not None and self._mod_import_worker.isRunning():
            InfoBar.info(title="提示", content="正在导入，请稍候", parent=self, duration=3000)
            return
        self._mod_import_worker = ModImportWorker(character, paths)
        self._mod_import_worker.progress.connect(
            lambda msg: InfoBar.success(title="导入完成", content=msg, parent=self, duration=3000)
        )
        self._mod_import_worker.error.connect(
            lambda msg: InfoBar.warning(title="导入失败", content=msg, parent=self, duration=5000)
        )
        self._mod_import_worker.finished.connect(self._on_mod_import_finished)
        self._mod_import_worker.start()
        self.set_status(f"正在导入 {len(paths)} 个文件...")

    def _on_mod_import_finished(self) -> None:
        self.rebuild_mod_grid()
        self.set_status("导入完成")

    def _open_mod_folder(self) -> None:
        character = self.selected_character
        if character is None:
            InfoBar.info(title="提示", content="请先选择一个角色", parent=self, duration=3000)
            return
        try:
            os.startfile(character.path)
        except OSError as exc:
            InfoBar.error(title="打开失败", content=str(exc), parent=self, duration=5000)

    def refresh_all(self) -> None:
        self.scan_characters()
        self.set_status("Refreshed.")

    def set_status(self, text: str) -> None:
        self.home_page.status_label.setText(text)

    def _toggle_character_visibility(self, character: Character, hidden: bool) -> None:
        self.config_service.toggle_hidden_character(self.editor_active_game, character.name, hidden)
        if self.active_game == self.editor_active_game:
            self.scan_characters()
