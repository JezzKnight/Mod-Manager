from __future__ import annotations

import json
import os

from .constants import CONFIG_FILE
from ..utils.paths import base_dir


class ConfigService:
    @staticmethod
    def _config_path() -> str:
        return os.path.join(base_dir(), CONFIG_FILE)

    def load_main_folder(self) -> str:
        path = self._config_path()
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
            with open(self._config_path(), "w", encoding="utf-8") as file:
                json.dump({"main_folder": main_folder}, file, ensure_ascii=False, indent=2)
        except OSError:
            pass
