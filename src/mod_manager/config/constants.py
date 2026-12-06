from __future__ import annotations

from PySide6.QtCore import QSize

APP_TITLE = "MOD Manager"
GAME_NAMES = ("终末地", "鸣朝", "绝区零", "崩坏:星穹铁道", "原神")
CONFIG_DIR = "config"
CONFIG_FILE = "mod_manager_config.json"
DISABLED_PREFIX = "DISABLED "

CHAR_ICON_REL = ("resources", "icons")
GAME_ICON_DIRS = {"终末地": "ZMD", "鸣朝": "MC", "绝区零": "ZZZ", "崩坏:星穹铁道": "SR", "原神": "YS"}
ASSETS_DIR = "assets"

# 3DMigoto 注入的游戏进程名（取自各游戏 XXMI importer 的配置），用于"切换 MOD 后
# 自动刷新"时判定游戏窗口。一个游戏可能有多个（国服 / 国际服 / Beta）。
GAME_PROCESSES = {
    "终末地": ("Endfield.exe",),
    "鸣朝": ("Client-Win64-Shipping.exe",),
    "绝区零": ("ZenlessZoneZero.exe", "ZenlessZoneZeroBeta.exe"),
    "崩坏:星穹铁道": ("StarRail.exe",),
    "原神": ("GenshinImpact.exe", "YuanShen.exe"),
}
# 3DMigoto 的 reload_config 默认绑定键（VK_F10），XXMI 各 importer 均沿用此键
DEFAULT_REFRESH_VK = 0x79  # VK_F10
# "切回游戏时刷新"轮询前台窗口的间隔（毫秒）
REFRESH_POLL_MS = 300
WINDOW_ICON = "favicon.ico"

PREVIEW_NAMES = (
    "preview.png",
    "preview.jpg",
    "preview.jpeg",
    "thumb.png",
    "thumb.jpg",
    "cover.png",
    "cover.jpg",
    "icon.png",
    "icon.jpg",
)

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
ARCHIVE_FILTER = "Archive files (*.zip *.rar *.7z);;All files (*.*)"
IMAGE_FILTER = "Image files (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;All files (*.*)"

THUMB_SIZE = QSize(280, 210)
CHAR_AVATAR_SIZE = QSize(90, 90)
EDITOR_AVATAR_SIZE = QSize(64, 56)
