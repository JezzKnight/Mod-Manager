# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```sh
# Run the app (dev)
python run.py

# Install from source
pip install -e .

# Run all tests
python -m pytest tests/ -v

# Run a single test file
python -m pytest tests/test_utils.py -v
```

No linter or formatter is configured. Tests use plain `pytest` (no tox/nox).

## Architecture

This is a **PySide6 desktop app** for managing game character mod folders. It uses a QStackedWidget for page navigation.

### Layer summary

| Layer | Purpose |
|---|---|
| `config/` | App-wide constants (`constants.py`) and JSON config persistence (`settings.py`) |
| `models/` | Immutable `@dataclass(frozen=True)` data objects: `Character`, `ModEntry`, `ImportResult` |
| `services/` | Business logic — `CharacterService` and `ModService`. Stateless (static methods or pure instance methods). `ModService.toggle_mod()` renames folders on disk (add/remove `"DISABLED "` prefix). |
| `ui/` | All Qt widgets. `main_window.py` is the **single controller** that owns all state, wires signals, and delegates to services. Pages are builder objects (`HomePage`, `EditorPage`) that construct QWidgets and expose inner widget references as attributes. `ModCard` is the only custom widget. |
| `utils/` | Pure functions for filesystem and path resolution — no Qt dependency. |

### Data flow

1. User selects a main folder → persisted to `mod_manager_config.json` via `ConfigService`
2. `CharacterService` scans the main folder's subdirectories as characters
3. `ModService` lists subdirectories inside a character folder as mods; toggles by renaming with a `"DISABLED "` prefix
4. Character icons live in `resources/icons/<name>.png`; preview images are discovered inside mod folders by checking known filenames (`preview.png`, `cover.jpg`, etc.), falling back to any image file

### Key files

- `src/mod_manager/ui/main_window.py` — the controller/orchestrator; all signal connections, state (`main_folder`, `characters`, `selected_character_name`), and page refresh logic
- `src/mod_manager/ui/pages/` — `HomePage` and `EditorPage` are builder classes, not QWidget subclasses; call `.build()` to get the widget
- `src/mod_manager/utils/filesystem.py` — `find_preview_image()`, `display_mod_name()`, `toggle_mod_name()`, `parse_character_list()`
- `src/mod_manager/utils/paths.py` — `base_dir()` resolves relative to the source tree in dev, or `sys.executable` when frozen (PyInstaller)
- `src/mod_manager/config/settings.py` — `ConfigService` reads/writes the main folder path from a JSON file next to the app

### Character list

`chara_list.json` at the repo root is a JSON array of character names used for batch import. Format: root array or `{"characters": [...]}`. `parse_character_list()` handles both.

### mod_manager_config.json

Stores the user's selected main folder. This file is gitignored — it's user-local state and should never be committed.
