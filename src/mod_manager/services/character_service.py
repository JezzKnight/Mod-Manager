from __future__ import annotations

import json
import os
import shutil

from PySide6.QtGui import QPixmap

from ..models.character import Character
from ..models.mod_entry import ImportResult
from ..utils.filesystem import is_dir, parse_character_list, safe_listdir
from ..utils.paths import character_icon_path


class CharacterService:
    @staticmethod
    def character_path(main_folder: str, name: str) -> str:
        return os.path.join(main_folder, name)

    def list_characters(self, main_folder: str, game_name: str = "") -> list[Character]:
        if not main_folder or not is_dir(main_folder):
            return []
        return [
            Character(name=name, path=self.character_path(main_folder, name), icon_path=character_icon_path(name, game_name))
            for name in safe_listdir(main_folder)
            if is_dir(self.character_path(main_folder, name))
        ]

    def create_character(self, main_folder: str, name: str, game_name: str = "") -> Character:
        if any(ch in name for ch in r'\/:*?"<>|'):
            raise ValueError(r'名称不能包含 \ / : * ? " < > |')
        path = self.character_path(main_folder, name)
        if is_dir(path):
            raise FileExistsError("该文件夹已存在")
        os.makedirs(path, exist_ok=True)
        return Character(name=name, path=path, icon_path=character_icon_path(name, game_name))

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

    def rename_character(self, character: Character, new_name: str, game_name: str = "") -> Character:
        if any(ch in new_name for ch in r'\/:*?"<>|'):
            raise ValueError(r'名称不能包含 \ / : * ? " < > |')
        new_path = self.character_path(os.path.dirname(character.path), new_name)
        if is_dir(new_path) and new_path != character.path:
            raise FileExistsError("该文件夹已存在")
        os.rename(character.path, new_path)
        new_icon = character_icon_path(new_name, game_name)
        if os.path.isfile(character.icon_path):
            os.rename(character.icon_path, new_icon)
        return Character(name=new_name, path=new_path, icon_path=new_icon)
