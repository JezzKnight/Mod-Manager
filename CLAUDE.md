# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment

The project uses a **conda virtual environment** named `Mod_Manager`. Always prefix Python commands with `conda run -n Mod_Manager` or activate the environment first:

```sh
# Option 1: Run via conda run
conda run -n Mod_Manager python run.py

# Option 2: Activate then run
conda activate Mod_Manager
python run.py
```

## Commands

```sh
# Run the app (dev)
conda run -n Mod_Manager python run.py

# Install from source
conda run -n Mod_Manager pip install -e .

# Run all tests
conda run -n Mod_Manager python -m pytest tests/ -v

# Run a single test file
conda run -n Mod_Manager python -m pytest tests/test_utils.py -v
```

No linter or formatter is configured. Tests use plain `pytest` (no tox/nox).

## Mandatory Change Logging

Whenever modifying code, Claude must:

1.Read:
   `./version.md`

2. Update:
   `./version.md`

3. Include:
    According to the content of `./version.md`, continue to supplement the current changes. It is necessary to clearly record the specific change date, the changed file, the changed content, the change effect and the reason.

4. Never overwrite previous logs.

5. A task is NOT complete until the changelog is updated.

Format:

```md
## version x.x.x - Modified point one + Modified point two + ......

**date**: Year-Month-Day

### Modified point one
- xxx

### Modified point two
- xxx
```

## Architecture

This is a **PySide6 desktop app** using **PySide6-Fluent-Widgets** (qfluentwidgets) for the UI. It uses a `FluentWindow` with `NavigationInterface` sidebar for page navigation.

### Layer summary

| Layer | Purpose |
|---|---|
| `config/` | App-wide constants (`constants.py`) and JSON config persistence (`settings.py`) |
| `models/` | Immutable `@dataclass(frozen=True)` data objects: `Character`, `ModEntry`, `ImportResult` |
| `services/` | Business logic — `CharacterService` and `ModService`. Stateless (static methods or pure instance methods). `ModService.toggle_mod()` renames folders on disk (add/remove `"DISABLED "` prefix). |
| `ui/` | All Qt widgets built on qfluentwidgets. `main_window.py` is the **single controller** that owns all state, wires signals, and delegates to services. Pages are `QWidget` subclasses. `ModCard` inherits from `CardWidget`. |
| `utils/` | Pure functions for filesystem and path resolution — no Qt dependency. |

### Fluent Widgets

UI uses `FluentWindow` (sidebar navigation), `SegmentedWidget` (game switching), `SettingCardGroup` (settings), `CardWidget` (mod cards), `FlowLayout` (mod grid), `InfoBar` (notifications), `Dialog` (confirmations). Dark theme applied via `setTheme(Theme.DARK)` in `main.py`.

### Data flow

1. User selects a main folder → persisted to `mod_manager_config.json` via `ConfigService`
2. `CharacterService` scans the main folder's subdirectories as characters
3. `ModService` lists subdirectories inside a character folder as mods; toggles by renaming with a `"DISABLED "` prefix
4. Character icons live in `resources/icons/<name>.png`; preview images are discovered inside mod folders by checking known filenames (`preview.png`, `cover.jpg`, etc.), falling back to any image file

### Key files

- `src/mod_manager/ui/main_window.py` — the controller/orchestrator; `FluentWindow` subclass, all signal connections, state (`active_game`, `characters`, `selected_character_name`), and page refresh logic
- `src/mod_manager/ui/pages/` — `HomePage`, `EditorPage`, `SettingsPage` are `QWidget` subclasses with UI built in `__init__`
- `src/mod_manager/ui/widgets/mod_card.py` — `ModCard(CardWidget)` with preview image, enable/disable toggle, and expandable shortcut panel
- `src/mod_manager/utils/filesystem.py` — `find_preview_image()`, `display_mod_name()`, `toggle_mod_name()`, `parse_character_list()`
- `src/mod_manager/utils/paths.py` — `base_dir()` resolves relative to the source tree in dev, or `sys.executable` when frozen (PyInstaller)
- `src/mod_manager/config/settings.py` — `ConfigService` reads/writes multi-game folder config from `mod_manager_config.json`

### Character list

`chara_list.json` at the repo root is a JSON array of character names used for batch import. Format: root array or `{"characters": [...]}`. `parse_character_list()` handles both.

### mod_manager_config.json

Stores the user's selected main folder. This file is gitignored — it's user-local state and should never be committed.
