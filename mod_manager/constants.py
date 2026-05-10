# -*- coding: utf-8 -*-
from __future__ import annotations

from PySide6.QtCore import QSize


APP_TITLE = "MOD Manager"
CONFIG_FILE = "mod_manager_config.json"
DISABLED_PREFIX = "DISABLED "

CHAR_ICON_REL = ("Resource", "icon")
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
ARCHIVE_FILTER = "Archive files (*.zip *.rar *.7z *.tar *.gz);;All files (*.*)"
IMAGE_FILTER = "Image files (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;All files (*.*)"

THUMB_SIZE = QSize(280, 210)
CHAR_AVATAR_SIZE = QSize(150, 120)
EDITOR_AVATAR_SIZE = QSize(64, 56)
