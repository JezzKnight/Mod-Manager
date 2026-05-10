# -*- coding: utf-8 -*-
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Character:
    name: str
    path: str
    icon_path: str


@dataclass(frozen=True)
class ModEntry:
    folder_name: str
    path: str
    display_name: str
    disabled: bool
    preview_path: str | None = None
