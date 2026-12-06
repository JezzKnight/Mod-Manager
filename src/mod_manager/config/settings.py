from __future__ import annotations

import json
import os

from .constants import DEFAULT_REFRESH_VK, GAME_NAMES
from ..utils.paths import config_path


class ConfigService:
    @staticmethod
    def _config_path() -> str:
        return config_path()

    def _load(self) -> dict:
        path = self._config_path()
        if not os.path.isfile(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}

    def _save(self, data: dict) -> None:
        try:
            with open(self._config_path(), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Game folders
    # ------------------------------------------------------------------

    def load_games(self) -> dict[str, str]:
        data = self._load()
        games = data.get("games", {})
        if not isinstance(games, dict):
            return {}
        return {name: os.path.normpath(path) for name, path in games.items() if path}

    def save_game_folder(self, game_name: str, folder: str) -> None:
        data = self._load()
        if "games" not in data:
            data["games"] = {}
        data["games"][game_name] = os.path.normpath(folder)
        self._save(data)

    def get_game_folder(self, game_name: str) -> str:
        return self.load_games().get(game_name, "")

    # ------------------------------------------------------------------
    # Active game
    # ------------------------------------------------------------------

    def load_active_game(self) -> str:
        data = self._load()
        active = data.get("active_game", "")
        if active in GAME_NAMES:
            return active
        return GAME_NAMES[0]

    def save_active_game(self, game_name: str) -> None:
        data = self._load()
        data["active_game"] = game_name
        self._save(data)

    # ------------------------------------------------------------------
    # Game enabled state
    # ------------------------------------------------------------------

    def load_game_enabled(self) -> dict[str, bool]:
        data = self._load()
        enabled = data.get("game_enabled", {})
        if not isinstance(enabled, dict):
            return {}
        return {name: enabled.get(name, True) for name in GAME_NAMES}

    def save_game_enabled(self, name: str, is_enabled: bool) -> None:
        data = self._load()
        if "game_enabled" not in data:
            data["game_enabled"] = {}
        data["game_enabled"][name] = is_enabled
        self._save(data)

    # ------------------------------------------------------------------
    # Repository folder
    # ------------------------------------------------------------------

    def load_repo_folder(self) -> str:
        data = self._load()
        path = data.get("repo_folder", "")
        return os.path.normpath(path) if path else ""

    def save_repo_folder(self, folder: str) -> None:
        data = self._load()
        data["repo_folder"] = os.path.normpath(folder)
        self._save(data)

    # ------------------------------------------------------------------
    # Hidden characters
    # ------------------------------------------------------------------

    def load_hidden_characters(self, game_name: str) -> set[str]:
        data = self._load()
        hidden = data.get("hidden_characters", {})
        if not isinstance(hidden, dict):
            return set()
        return set(hidden.get(game_name, []))

    def save_hidden_characters(self, game_name: str, names: set[str]) -> None:
        data = self._load()
        if "hidden_characters" not in data:
            data["hidden_characters"] = {}
        data["hidden_characters"][game_name] = sorted(names)
        self._save(data)

    def toggle_hidden_character(self, game_name: str, name: str, hidden: bool) -> None:
        names = self.load_hidden_characters(game_name)
        if hidden:
            names.add(name)
        else:
            names.discard(name)
        self.save_hidden_characters(game_name, names)

    # ------------------------------------------------------------------
    # Character view state (persist grid/carousel per character)
    # ------------------------------------------------------------------

    def load_character_states(self) -> dict[str, dict]:
        data = self._load()
        states = data.get("character_states", {})
        if not isinstance(states, dict):
            return {}
        return states

    def save_character_state(self, game_name: str, character_name: str, state: dict) -> None:
        data = self._load()
        if "character_states" not in data:
            data["character_states"] = {}
        key = f"{game_name}:{character_name}"
        data["character_states"][key] = state
        self._save(data)

    # ------------------------------------------------------------------
    # Auto refresh (inject 3DMigoto's reload key after a MOD switch)
    # ------------------------------------------------------------------

    def load_auto_refresh(self) -> dict:
        data = self._load()
        cfg = data.get("auto_refresh", {})
        if not isinstance(cfg, dict):
            cfg = {}
        try:
            vk = int(cfg.get("hotkey_vk", DEFAULT_REFRESH_VK))
        except (TypeError, ValueError):
            vk = DEFAULT_REFRESH_VK
        return {
            "enabled": bool(cfg.get("enabled", True)),
            "on_focus": bool(cfg.get("on_focus", True)),
            "immediate": bool(cfg.get("immediate", False)),
            "hotkey_vk": vk if 0 < vk < 256 else DEFAULT_REFRESH_VK,
        }

    def save_auto_refresh(self, **changes) -> None:
        data = self._load()
        cfg = data.get("auto_refresh")
        if not isinstance(cfg, dict):
            cfg = {}
        cfg.update(changes)
        data["auto_refresh"] = cfg
        self._save(data)

    # ------------------------------------------------------------------
    # Legacy
    # ------------------------------------------------------------------

    def load_main_folder(self) -> str:
        return self.get_game_folder(self.load_active_game())

    def save_main_folder(self, main_folder: str) -> None:
        active = self.load_active_game()
        self.save_game_folder(active, main_folder)
