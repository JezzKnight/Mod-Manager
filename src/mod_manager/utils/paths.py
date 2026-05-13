from __future__ import annotations

import os
import sys

from ..config.constants import ASSETS_DIR, CHAR_ICON_REL, CONFIG_FILE, WINDOW_ICON


def base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def config_path() -> str:
    return os.path.join(base_dir(), CONFIG_FILE)


def assets_dir() -> str:
    return os.path.join(base_dir(), ASSETS_DIR)


def window_icon_path() -> str:
    return os.path.join(assets_dir(), WINDOW_ICON)


def character_icon_dir() -> str:
    return os.path.join(base_dir(), *CHAR_ICON_REL)


def character_icon_path(character_name: str) -> str:
    return os.path.join(character_icon_dir(), f"{character_name}.png")


def ensure_app_directories() -> None:
    os.makedirs(character_icon_dir(), exist_ok=True)
    os.makedirs(assets_dir(), exist_ok=True)
