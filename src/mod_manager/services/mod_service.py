from __future__ import annotations

import os
import shutil

from ..models.character import Character
from ..models.mod_entry import ImportResult, ModEntry
from ..utils.filesystem import (
    display_mod_name,
    find_preview_image,
    is_dir,
    is_mod_disabled,
    safe_listdir,
    toggle_mod_name,
)


class ModService:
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
        mods.sort(key=lambda m: m.display_name.lower())
        return mods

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

    @staticmethod
    def delete_mod(mod: ModEntry) -> None:
        """Delete a mod folder from disk."""
        shutil.rmtree(mod.path)

    def enable_single_mod(self, character: Character, target: ModEntry) -> ModEntry | None:
        """Enable target mod and disable all others for this character."""
        all_mods = self.list_mods(character)
        result = None
        for m in all_mods:
            if m.path == target.path and m.disabled:
                result = self.toggle_mod(m)
            elif m.path != target.path and not m.disabled:
                self.toggle_mod(m)
            elif m.path == target.path and not m.disabled:
                result = m
        return result

    @staticmethod
    def unique_dest_path(folder: str, filename: str) -> str:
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
