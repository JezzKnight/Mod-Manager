from __future__ import annotations

import os
from typing import Any

from ..config.constants import DISABLED_PREFIX, IMAGE_EXTENSIONS, PREVIEW_NAMES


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


def is_mod_disabled(folder_name: str) -> bool:
    return folder_name.startswith(DISABLED_PREFIX)


def display_mod_name(folder_name: str) -> str:
    if is_mod_disabled(folder_name):
        return folder_name[len(DISABLED_PREFIX):]
    return folder_name


def toggle_mod_name(folder_name: str) -> str:
    if is_mod_disabled(folder_name):
        return folder_name[len(DISABLED_PREFIX):]
    return DISABLED_PREFIX + folder_name


def find_preview_image(mod_folder: str) -> str | None:
    names_lower = {name.lower(): name for name in safe_listdir(mod_folder)}
    for wanted in PREVIEW_NAMES:
        if wanted in names_lower:
            path = os.path.join(mod_folder, names_lower[wanted])
            if os.path.isfile(path):
                return path

    for name in sorted(names_lower.values(), key=str.lower):
        path = os.path.join(mod_folder, name)
        if name.lower().endswith(IMAGE_EXTENSIONS) and os.path.isfile(path):
            return path
    return None


def parse_character_list(data: Any) -> list[str]:
    if isinstance(data, list):
        return [str(item).strip() for item in data if str(item).strip()]
    if isinstance(data, dict) and "characters" in data:
        return parse_character_list(data["characters"])
    return []
