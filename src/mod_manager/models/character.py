from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Character:
    name: str
    path: str
    icon_path: str
