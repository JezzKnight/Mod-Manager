from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QWidget,
)

from qfluentwidgets import (
    FluentIcon,
    PushSettingCard,
    ScrollArea,
    SettingCardGroup,
    SwitchSettingCard,
    setTheme,
    Theme,
    qconfig,
)
from qfluentwidgets.common.style_sheet import isDarkTheme

from ...config.constants import GAME_NAMES


class SettingsPage(QWidget):
    folder_choose_requested = Signal(str)
    repo_folder_requested = Signal()
    game_enabled_changed = Signal(str, bool)  # game_name, enabled
    # Auto-refresh option changed: key ("enabled" / "on_focus" / "immediate"), value
    auto_refresh_changed = Signal(str, bool)

    def __init__(self) -> None:
        super().__init__()

        self.folder_cards: dict[str, PushSettingCard] = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = ScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        root = QVBoxLayout(content)
        root.setContentsMargins(36, 36, 36, 36)
        root.setSpacing(24)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        self._title_label = QLabel("设置")
        root.addWidget(self._title_label)

        # Game enabled switches
        self._game_enabled_group = SettingCardGroup("游戏开关", self)
        self._game_switches: dict[str, SwitchSettingCard] = {}
        for name in GAME_NAMES:
            card = SwitchSettingCard(
                icon=FluentIcon.GAME,
                title=name,
                content="关闭后各界面不再显示此游戏",
                parent=self,
            )
            card.switchButton.checkedChanged.connect(
                lambda checked, n=name: self._on_game_switch_toggled(n, checked)
            )
            self._game_enabled_group.addSettingCard(card)
            self._game_switches[name] = card
        root.addWidget(self._game_enabled_group)

        # Game paths (visible only while the corresponding game is enabled)
        self._path_group = SettingCardGroup("游戏路径", self)
        for name in GAME_NAMES:
            card = PushSettingCard(
                text="选择文件夹",
                icon=FluentIcon.FOLDER,
                title=name,
                content="未设置",
                parent=self,
            )
            card.clicked.connect(lambda n=name: self.folder_choose_requested.emit(n))
            card.setVisible(False)
            self._path_group.addSettingCard(card)
            self.folder_cards[name] = card
        root.addWidget(self._path_group)

        # Repository path
        self._repo_group = SettingCardGroup("仓库路径", self)
        self._repo_card = PushSettingCard(
            text="选择文件夹",
            icon=FluentIcon.FOLDER,
            title="仓库",
            content="未设置",
            parent=self,
        )
        self._repo_card.clicked.connect(self.repo_folder_requested.emit)
        self._repo_group.addSettingCard(self._repo_card)
        root.addWidget(self._repo_group)

        # Auto refresh (send 3DMigoto's reload key after switching MODs)
        self._refresh_group = SettingCardGroup("MOD 刷新", self)

        self._refresh_enable_card = SwitchSettingCard(
            icon=FluentIcon.SYNC,
            title="切换 MOD 后自动刷新",
            content="免去每次都要切回游戏按 F10",
            parent=self,
        )
        self._refresh_enable_card.switchButton.checkedChanged.connect(
            lambda checked: self._on_auto_refresh_changed("enabled", checked)
        )
        self._refresh_group.addSettingCard(self._refresh_enable_card)

        self._refresh_focus_card = SwitchSettingCard(
            icon=FluentIcon.HISTORY,
            title="切回游戏时刷新",
            content="不抢焦点：等你切回游戏的那一刻自动发送",
            parent=self,
        )
        self._refresh_focus_card.switchButton.checkedChanged.connect(
            lambda checked: self._on_auto_refresh_changed("on_focus", checked)
        )
        self._refresh_group.addSettingCard(self._refresh_focus_card)

        self._refresh_now_card = SwitchSettingCard(
            icon=FluentIcon.SPEED_HIGH,
            title="立即刷新",
            content="切换后立刻激活游戏窗口并发送（焦点会闪一下，适合置顶或用手柄时）",
            parent=self,
        )
        self._refresh_now_card.switchButton.checkedChanged.connect(
            lambda checked: self._on_auto_refresh_changed("immediate", checked)
        )
        self._refresh_group.addSettingCard(self._refresh_now_card)

        root.addWidget(self._refresh_group)

        # Appearance
        self._appearance_group = SettingCardGroup("外观", self)
        self._theme_card = SwitchSettingCard(
            icon=FluentIcon.BRUSH,
            title="深色主题",
            content="关闭后切换为浅色主题",
            parent=self,
        )
        self._theme_card.switchButton.checkedChanged.connect(self._on_theme_toggled)
        self._appearance_group.addSettingCard(self._theme_card)
        root.addWidget(self._appearance_group)

        # Init theme switch
        self._theme_card.switchButton.blockSignals(True)
        self._theme_card.switchButton.setChecked(isDarkTheme())
        self._theme_card.switchButton.blockSignals(False)

        self._apply_theme()
        qconfig.themeChanged.connect(self._apply_theme)
        root.addStretch()

    def _apply_theme(self) -> None:
        dark = isDarkTheme()
        self._title_label.setStyleSheet(
            f"color: {'#ffffff' if dark else '#333333'}; font-size: 22px; font-weight: bold; border: none; background: transparent;"
        )

    def _on_game_switch_toggled(self, game_name: str, enabled: bool) -> None:
        if game_name in self.folder_cards:
            self.folder_cards[game_name].setVisible(enabled)
        self.game_enabled_changed.emit(game_name, enabled)

    def _on_theme_toggled(self, checked: bool) -> None:
        setTheme(Theme.DARK if checked else Theme.LIGHT)

    def _on_auto_refresh_changed(self, key: str, value: bool) -> None:
        if key == "enabled":
            # The two trigger modes are meaningless while the feature is off
            self._refresh_focus_card.setEnabled(value)
            self._refresh_now_card.setEnabled(value)
        self.auto_refresh_changed.emit(key, value)

    def set_path(self, game_name: str, path: str) -> None:
        if game_name in self.folder_cards:
            self.folder_cards[game_name].setContent(path if path else "未设置")

    def set_repo_path(self, path: str) -> None:
        self._repo_card.setContent(path if path else "未设置")

    def set_game_enabled(self, name: str, enabled: bool) -> None:
        if name in self._game_switches:
            self._game_switches[name].switchButton.blockSignals(True)
            self._game_switches[name].switchButton.setChecked(enabled)
            self._game_switches[name].switchButton.blockSignals(False)
        if name in self.folder_cards:
            self.folder_cards[name].setVisible(enabled)

    def set_auto_refresh(self, cfg: dict) -> None:
        """Sync the three switches from config without emitting signals."""
        enabled = bool(cfg.get("enabled", True))
        pairs = (
            (self._refresh_enable_card, enabled),
            (self._refresh_focus_card, bool(cfg.get("on_focus", True))),
            (self._refresh_now_card, bool(cfg.get("immediate", False))),
        )
        for card, value in pairs:
            card.switchButton.blockSignals(True)
            card.switchButton.setChecked(value)
            card.switchButton.blockSignals(False)
        self._refresh_focus_card.setEnabled(enabled)
        self._refresh_now_card.setEnabled(enabled)
