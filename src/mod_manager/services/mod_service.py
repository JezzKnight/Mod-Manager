from __future__ import annotations

import os
import shutil
import tempfile

from ..models.character import Character
from ..models.mod_entry import ModEntry
from ..utils.archives import ARCHIVE_EXTS, extract_archive
from ..utils.filesystem import (
    display_mod_name,
    find_preview_image,
    is_dir,
    is_mod_disabled,
    safe_listdir,
    toggle_mod_name,
)

_INVALID_FOLDER_CHARS = set(r'<>:"/\|?*')
_WIN_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    f"COM{i}" for i in range(1, 10)
} | {f"LPT{i}" for i in range(1, 10)}


def _sanitize_folder_name(name: str) -> str:
    """Make an archive-derived folder name safe to use as a Windows folder name."""
    cleaned = "".join(c for c in name if c not in _INVALID_FOLDER_CHARS).strip(" .") or "MOD"
    if cleaned.upper() in _WIN_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned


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

    def extract_single_archive(self, character: Character, archive_path: str) -> str | None:
        """Extract one archive into the character's mod folder.

        Smart layout: a single top-level folder becomes the mod directly; anything
        else is wrapped in a folder named after the archive. Returns an error
        message, or None on success. The source archive is never modified.
        """
        if character is None or not is_dir(character.path):
            return "请先选择一个有效的角色"
        base = os.path.basename(archive_path)
        if not os.path.isfile(archive_path):
            return f"文件不存在: {base}"
        if os.path.splitext(archive_path)[1].lower() not in ARCHIVE_EXTS:
            return f"不支持的文件类型: {base}"

        try:
            with tempfile.TemporaryDirectory() as tmp:
                extract_archive(archive_path, tmp)
                entries = [e for e in os.listdir(tmp) if not e.startswith(".") and e != "__MACOSX"]
                if not entries:
                    return f"压缩包为空: {base}"

                if len(entries) == 1 and is_dir(os.path.join(tmp, entries[0])):
                    target = entries[0]
                    src = os.path.join(tmp, target)
                else:
                    target = _sanitize_folder_name(os.path.splitext(base)[0])
                    src = tmp

                dest = os.path.join(character.path, target)
                # Conflict check before writing anything into the character folder.
                if os.path.exists(dest):
                    return f"已存在同名文件夹: {target}"

                if src == tmp:
                    # Wrap every entry into a folder named after the archive.
                    os.makedirs(dest)
                    try:
                        for entry in entries:
                            shutil.move(os.path.join(tmp, entry), os.path.join(dest, entry))
                    except OSError:
                        shutil.rmtree(dest, ignore_errors=True)
                        raise
                else:
                    # Single top-level folder becomes the mod directly.
                    shutil.move(src, dest)
                return None
        except Exception as exc:
            return f"导入失败: {base} - {exc}"
