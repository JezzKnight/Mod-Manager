# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from typing import Any

from PySide6.QtGui import QPixmap

from .constants import DISABLED_PREFIX, IMAGE_EXTENSIONS, PREVIEW_NAMES
from .models import Character, ModEntry
from .paths import character_icon_path, config_path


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


@dataclass(frozen=True)
class ImportResult:
    total: int
    created: int
    errors: tuple[str, ...] = ()


class ConfigService:
    def load_main_folder(self) -> str:
        path = config_path()
        if not os.path.isfile(path):
            return ""
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            raw = (data.get("main_folder") or "").strip()
            return os.path.normpath(raw) if raw else ""
        except (json.JSONDecodeError, OSError):
            return ""

    def save_main_folder(self, main_folder: str) -> None:
        try:
            with open(config_path(), "w", encoding="utf-8") as file:
                json.dump({"main_folder": main_folder}, file, ensure_ascii=False, indent=2)
        except OSError:
            pass


class ModFileService:
    def character_path(self, main_folder: str, name: str) -> str:
        return os.path.join(main_folder, name)

    def list_characters(self, main_folder: str) -> list[Character]:
        if not main_folder or not is_dir(main_folder):
            return []
        return [
            Character(name=name, path=self.character_path(main_folder, name), icon_path=character_icon_path(name))
            for name in safe_listdir(main_folder)
            if is_dir(self.character_path(main_folder, name))
        ]

    def list_mods(self, character: Character | None) -> list[ModEntry]:
        if character is None or not is_dir(character.path):
            return []
        mods: list[ModEntry] = []
        for folder_name in safe_listdir(character.path):
            path = os.path.join(character.path, folder_name)
            if not is_dir(path):
                continue
            mods.append(
                ModEntry(
                    folder_name=folder_name,
                    path=path,
                    display_name=display_mod_name(folder_name),
                    disabled=is_mod_disabled(folder_name),
                    preview_path=find_preview_image(path),
                )
            )
        return mods

    def create_character(self, main_folder: str, name: str) -> Character:
        if any(ch in name for ch in r'\/:*?"<>|'):
            raise ValueError(r'名称不能包含 \ / : * ? " < > |')
        path = self.character_path(main_folder, name)
        if is_dir(path):
            raise FileExistsError("该文件夹已存在")
        os.makedirs(path, exist_ok=True)
        return Character(name=name, path=path, icon_path=character_icon_path(name))

    def delete_character(self, character: Character) -> None:
        shutil.rmtree(character.path)

    def import_characters_from_json(self, main_folder: str, json_path: str) -> ImportResult:
        with open(json_path, "r", encoding="utf-8") as file:
            raw = json.load(file)
        names = parse_character_list(raw)
        created = 0
        errors: list[str] = []
        for name in names:
            if any(ch in name for ch in r'\/:*?"<>|'):
                errors.append(name)
                continue
            path = self.character_path(main_folder, name)
            if not is_dir(path):
                try:
                    os.makedirs(path, exist_ok=True)
                    created += 1
                except OSError:
                    errors.append(name)
        return ImportResult(total=len(names), created=created, errors=tuple(errors))

    def import_avatar(self, character: Character, image_path: str) -> None:
        pix = QPixmap(image_path)
        if pix.isNull():
            raise ValueError("无法读取该图片")
        if not pix.save(character.icon_path, "PNG"):
            raise OSError("无法保存头像")

    def unique_dest_path(self, folder: str, filename: str) -> str:
        base, ext = os.path.splitext(filename)
        candidate = os.path.join(folder, filename)
        index = 1
        while os.path.exists(candidate):
            candidate = os.path.join(folder, f"{base} ({index}){ext}")
            index += 1
        return candidate

    def import_mod_archives(self, character: Character, archive_paths: list[str]) -> ImportResult:
        copied = 0
        errors: list[str] = []
        for src in archive_paths:
            try:
                shutil.copy2(src, self.unique_dest_path(character.path, os.path.basename(src)))
                copied += 1
            except OSError as exc:
                errors.append(f"{os.path.basename(src)}: {exc}")
        return ImportResult(total=len(archive_paths), created=copied, errors=tuple(errors))

    def toggle_mod(self, mod: ModEntry) -> ModEntry:
        new_name = toggle_mod_name(mod.folder_name)
        new_path = os.path.join(os.path.dirname(mod.path), new_name)
        os.rename(mod.path, new_path)
        return ModEntry(
            folder_name=new_name,
            path=new_path,
            display_name=display_mod_name(new_name),
            disabled=is_mod_disabled(new_name),
            preview_path=find_preview_image(new_path),
        )
