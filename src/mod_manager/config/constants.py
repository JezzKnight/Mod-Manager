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
