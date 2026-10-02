from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

from ..models.mod_entry import ShortcutEntry

_KEY_SWAP_RE = re.compile(r"^\[KeySwap_?(\d+)\]$", re.IGNORECASE)
_GENERIC_KEY_RE = re.compile(r"^\[key([^\]]*)\]", re.IGNORECASE)
_KEY_RE = re.compile(r"^key\s*=\s*(.+)$", re.IGNORECASE)
_VAR_RE = re.compile(r"^\$(\w+)\s*=", re.IGNORECASE)
_CONDITION_RE = re.compile(r"^condition\s*=\s*(.+)$", re.IGNORECASE)
# Files like DISABLED_BACKUP_xxx.ini are inactive copies and should never be parsed.
_BACKUP_FILE_RE = re.compile(r"^(?:DISABLED[_.\- ]|BACKUP[_.\- ])", re.IGNORECASE)
_MOUSE_KEYS = {"vk_lbutton", "vk_rbutton", "vk_mbutton"}

_MODIFIER_MAP = {
    "ctrl": "Ctrl",
    "no_ctrl": "",
    "shift": "Shift",
    "no_shift": "",
    "alt": "Alt",
    "no_alt": "",
    "no_modifiers": "",
}

_PUNCT_KEYS = {
    "vk_oem_plus": "=",
    "vk_oem_minus": "-",
    "vk_oem_comma": ",",
    "vk_oem_period": ".",
    "vk_oem_1": ";",
    "vk_oem_2": "/",
    "vk_oem_3": "`",
    "vk_oem_4": "[",
    "vk_oem_5": "\\",
    "vk_oem_6": "]",
    "vk_oem_7": "'",
}

_WORD_KEYS = {
    "vk_lbutton": "Mouse Left",
    "vk_rbutton": "Mouse Right",
    "vk_mbutton": "Mouse Middle",
    "vk_up": "↑",
    "vk_down": "↓",
    "vk_left": "←",
    "vk_right": "→",
    "vk_space": "Space",
    "vk_return": "Enter",
    "vk_tab": "Tab",
    "vk_escape": "Esc",
    "vk_back": "Backspace",
    "vk_delete": "Del",
    "vk_insert": "Insert",
    "vk_home": "Home",
    "vk_end": "End",
    "vk_prior": "PgUp",
    "vk_next": "PgDn",
    "vk_capital": "CapsLock",
    "vk_lshift": "Left Shift",
    "vk_rshift": "Right Shift",
    "vk_lcontrol": "Left Ctrl",
    "vk_rcontrol": "Right Ctrl",
    "vk_lmenu": "Left Alt",
    "vk_rmenu": "Right Alt",
    "vk_lwin": "Win",
    "vk_rwin": "Win",
    "vk_snapshot": "PrtSc",
    "vk_scroll": "ScrollLock",
    "vk_pause": "Pause",
    "vk_numlock": "NumLock",
    "vk_decimal": "Num.",
    "vk_multiply": "Num*",
    "vk_add": "Num+",
    "vk_subtract": "Num-",
    "vk_divide": "Num/",
    "up": "↑",
    "down": "↓",
    "left": "←",
    "right": "→",
    "/": "/",
    "_": "—",
}

_KEY_MAP: dict[str, str] = {}
_KEY_MAP.update(_WORD_KEYS)
_KEY_MAP.update(_PUNCT_KEYS)
for _i in range(10):
    _KEY_MAP[f"vk_numpad{_i}"] = f"Num{_i}"
for _i in range(1, 13):
    _KEY_MAP[f"vk_f{_i}"] = f"F{_i}"

# Reverse map used by _human_to_raw so an edited shortcut round-trips back into
# a valid INI token (e.g. human "↑" -> raw "VK_UP", not the literal arrow).
_HUMAN_TO_RAW: dict[str, str] = {
    "↑": "VK_UP",
    "up": "VK_UP",
    "↓": "VK_DOWN",
    "down": "VK_DOWN",
    "←": "VK_LEFT",
    "left": "VK_LEFT",
    "→": "VK_RIGHT",
    "right": "VK_RIGHT",
    "space": "VK_SPACE",
    "enter": "VK_RETURN",
    "esc": "VK_ESCAPE",
    "tab": "VK_TAB",
    "backspace": "VK_BACK",
    "del": "VK_DELETE",
    "insert": "VK_INSERT",
    "home": "VK_HOME",
    "end": "VK_END",
    "pgup": "VK_PRIOR",
    "pgdn": "VK_NEXT",
    "capslock": "VK_CAPITAL",
    "numlock": "VK_NUMLOCK",
    "mouse left": "VK_LBUTTON",
    "mouse right": "VK_RBUTTON",
    "mouse middle": "VK_MBUTTON",
}
for _i in range(10):
    _HUMAN_TO_RAW[f"num{_i}"] = f"VK_NUMPAD{_i}"


def _vk_to_human(token: str) -> str:
    """Fallback for unknown vk_* codes: vk_insert -> Insert, vk_lwin -> Lwin."""
    name = token[3:]
    return " ".join(w[:1].upper() + w[1:] for w in name.split("_"))


def _humanize_key(raw: str) -> str:
    raw = raw.strip()
    if not raw or raw == "_":
        return "—"

    parts = raw.split()
    modifiers: list[str] = []
    keys: list[str] = []

    # 3DMigoto treats space-separated key names as ONE combination ("Shift Q"),
    # so every non-modifier token belongs to the key -- not just the first one.
    # "shift no_ctrl r 1" is Shift+R+1; keeping only "r" collapsed nine distinct
    # hotkeys into the same display value.
    for part in parts:
        part_lower = part.lower()
        if part_lower in _MODIFIER_MAP:
            label = _MODIFIER_MAP[part_lower]
            if label:
                modifiers.append(label)
        elif part_lower in _KEY_MAP:
            keys.append(_KEY_MAP[part_lower])
        elif part_lower.startswith("vk_"):
            keys.append(_vk_to_human(part_lower))
        else:
            keys.append(part.upper() if len(part) > 1 else part)

    if not keys and not modifiers:
        return raw

    return "+".join(modifiers + keys)


def _var_name(raw: str) -> str | None:
    m = _VAR_RE.search(raw)
    return m.group(1) if m else None


def _shortcut_label(index: int, section_name: str | None, var: str | None) -> str:
    """Pick a human-readable label for a shortcut section.

    - [KeyMenu], [KeySwapTattoo], [Keyhairstyle] ... use the section name
    - [Key$Makeup], [KeySwap0] ... use the toggled $variable
    - Numbered swaps with no variable fall back to "Swap N"
    """
    if section_name:
        base = (var or section_name[1:]) if section_name.startswith("$") else section_name
    elif var:
        base = var
    else:
        base = f"Swap {index}"
    words = [w for w in re.split(r"[_.\s]+", base) if w]
    return " ".join(w[:1].upper() + w[1:] for w in words)


def _is_mouse_key(raw: str) -> bool:
    return any(t.lower() in _MOUSE_KEYS for t in raw.split())


def find_ini_files(mod_folder: str) -> list[str]:
    root = Path(mod_folder)
    if not root.is_dir():
        return []
    return [
        str(p) for p in sorted(root.rglob("*.ini"))
        if p.is_file() and not _BACKUP_FILE_RE.match(p.name)
    ]


def _parse_key_swaps(
    lines: list[str],
) -> Iterator[tuple[int, list[str], str | None, str | None, str | None]]:
    """Yield (index, raw_keys, variable_name, condition, section_name) per key section.

    A section may declare several `key = ...` lines that all trigger the same
    action (e.g. left + right mouse button), so raw_keys is always a list.
    """
    inside = False
    index = -1
    raw_keys: list[str] = []
    var: str | None = None
    condition: str | None = None
    section_name: str | None = None

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(";"):
            continue

        m = _KEY_SWAP_RE.match(stripped)
        gm = _GENERIC_KEY_RE.match(stripped) if not m else None
        if m or gm:
            if inside and raw_keys:
                yield index, raw_keys, var, condition, section_name
            inside = True
            if m:
                index = int(m.group(1))
                section_name = None
            else:
                index = -1
                section_name = gm.group(1) if gm.group(1) else gm.group(0)[4:-1]
            raw_keys = []
            var = None
            condition = None
            continue

        if inside and stripped.startswith("["):
            if raw_keys:
                yield index, raw_keys, var, condition, section_name
            inside = False
            continue

        if inside:
            km = _KEY_RE.match(stripped)
            if km:
                raw_keys.append(km.group(1).strip())
                continue
            if var is None:
                v = _var_name(stripped)
                if v:
                    var = v
            cm = _CONDITION_RE.match(stripped)
            if cm:
                condition = cm.group(1).strip()

    if inside and raw_keys:
        yield index, raw_keys, var, condition, section_name


def parse_shortcuts(mod_folder: str) -> list[ShortcutEntry]:
    ini_files = find_ini_files(mod_folder)
    if not ini_files:
        return []

    seen: set[str] = set()
    entries: list[ShortcutEntry] = []

    for ini_path in ini_files:
        try:
            with open(ini_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except OSError:
            continue

        for index, raw_keys, var, _condition, section_name in _parse_key_swaps(lines):
            # `condition = ...` is deliberately NOT used to drop entries: `$active`
            # is a mod-author variable with no fixed meaning. Most mods reset it
            # every frame in [Present] and gate their hotkeys on `$active == 1`
            # ("only while the character is on screen"), but others gate on
            # `$active == 0` -- with the same `post $active = 0` reset and nothing
            # ever setting it to 1, that condition is simply always true. Both are
            # real, pressable bindings. An earlier version dropped `$active == 0`
            # entries, which silently discarded every shortcut of mods written
            # that way (e.g. test/ZZ/待适配MOD).
            label = _shortcut_label(index, section_name, var)
            for raw_key in raw_keys:
                # Mouse-button bindings (hold/click/drag helpers) are not keyboard shortcuts.
                if _is_mouse_key(raw_key):
                    continue
                human = _humanize_key(raw_key)
                if human == "—":
                    continue
                dedup = f"{label}|{human}"
                if dedup not in seen:
                    seen.add(dedup)
                    entries.append(ShortcutEntry(
                        label=label, key=human,
                        ini_path=ini_path, section_index=index,
                        section_name=section_name or "", raw_key=raw_key,
                    ))

    return entries


def _human_to_raw(human: str) -> str:
    """Convert human-readable key like Ctrl+7 back to raw INI format.

    Handles arrow/special keys so the value written back to the INI is a valid
    token (VK_UP / VK_SPACE / ...), not the display glyph.
    """
    parts = human.split("+")
    modifiers = {"ctrl", "shift", "alt"}
    present = set()
    key_parts: list[str] = []
    for p in parts:
        p_lower = p.lower()
        if p_lower in modifiers:
            present.add(p_lower)
        else:
            key_parts.append(p)

    raw_parts = []
    for mod in ("ctrl", "shift", "alt"):
        raw_parts.append(mod if mod in present else f"no_{mod}")

    # Mirror _humanize_key: a combination keeps every key, so editing a
    # "Shift+r+1" binding writes all three tokens back instead of dropping two.
    for key_part in key_parts:
        kl = key_part.strip().lower()
        if kl in _HUMAN_TO_RAW:
            raw_parts.append(_HUMAN_TO_RAW[kl])
        elif kl.startswith("vk_"):
            raw_parts.append(key_part.strip().upper())
        else:
            # lowercase single-letter keys (INI convention: key = n, not key = N)
            raw_parts.append(kl if len(kl) == 1 else key_part.strip())
    return " ".join(raw_parts)


def update_key_in_ini(entry: ShortcutEntry, new_raw: str) -> None:
    """Replace every key= value inside a specific INI section.

    Sections that bind several keys to the same action keep all bindings in
    sync, so a single edit updates every `key = ...` line in the section.
    """
    if not entry.ini_path:
        raise ValueError("ShortcutEntry has no ini_path")
    with open(entry.ini_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    if entry.section_index >= 0:
        section_pattern = re.compile(rf"^\[KeySwap_?{entry.section_index}\]$", re.IGNORECASE)
    elif entry.section_name:
        section_pattern = re.compile(rf"^\[key{re.escape(entry.section_name)}\]", re.IGNORECASE)
    else:
        raise ValueError(f"ShortcutEntry has no section info: {entry.label}")

    in_section = False
    found = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if section_pattern.match(stripped):
            in_section = True
            continue
        if in_section:
            if stripped.startswith("[") and not _KEY_RE.match(stripped):
                break
            if _KEY_RE.match(stripped):
                lines[i] = f"key = {new_raw}\n"
                found = True

    if not found:
        raise ValueError(f"No key= line found in section: {entry.section_name or entry.section_index}")

    with open(entry.ini_path, "w", encoding="utf-8", errors="ignore") as f:
        f.writelines(lines)
