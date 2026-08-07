from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModEntry:
    folder_name: str
    path: str
    display_name: str
    disabled: bool
    preview_path: str | None = None


@dataclass(frozen=True)
class ImportResult:
    total: int
    created: int
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class ShortcutEntry:
    label: str
    key: str
    ini_path: str | None = None
    section_index: int = -1
    section_name: str = ""
    raw_key: str = ""
