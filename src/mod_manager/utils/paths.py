from __future__ import annotations

import os
import sys

from ..config.constants import ASSETS_DIR, CHAR_ICON_REL, CONFIG_DIR, CONFIG_FILE, GAME_ICON_DIRS, WINDOW_ICON


def base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def config_dir() -> str:
    return os.path.join(base_dir(), CONFIG_DIR)


def config_path() -> str:
    """配置文件的绝对路径。

    所在目录不存在时自动创建 —— 应用首次运行时（或用户删除了 config/ 目录之后）
    正是这种情况，因此调用方无需自行保证目录存在。
    """
    os.makedirs(config_dir(), exist_ok=True)
    return os.path.join(config_dir(), CONFIG_FILE)


def assets_dir() -> str:
    return os.path.join(base_dir(), ASSETS_DIR)


def window_icon_path() -> str:
    return os.path.join(assets_dir(), WINDOW_ICON)


def character_icon_dir() -> str:
    return os.path.join(base_dir(), *CHAR_ICON_REL)


def character_icon_path(character_name: str, game_name: str = "") -> str:
    if game_name and game_name in GAME_ICON_DIRS:
        return os.path.join(character_icon_dir(), GAME_ICON_DIRS[game_name], f"{character_name}.png")
    return os.path.join(character_icon_dir(), f"{character_name}.png")


def ensure_app_directories() -> None:
    os.makedirs(config_dir(), exist_ok=True)
    os.makedirs(character_icon_dir(), exist_ok=True)
    os.makedirs(assets_dir(), exist_ok=True)
    for sub in GAME_ICON_DIRS.values():
        os.makedirs(os.path.join(character_icon_dir(), sub), exist_ok=True)
