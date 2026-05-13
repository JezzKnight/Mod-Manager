from __future__ import annotations

HOME_TOOLBAR_STYLE = """
#homeToolbar {
    background: #263238;
}
#homeToolbar QLabel {
    color: #ffffff;
    background: transparent;
}
#homeToolbar QPushButton {
    background: #455a64;
    color: #ffffff;
    border: 1px solid #607d8b;
    padding: 5px 10px;
    font: 9pt "Segoe UI";
}
#homeToolbar QPushButton:hover {
    background: #546e7a;
}
"""

FOLDER_BUTTON_STYLE = """
QPushButton {
    background: #ffd54f;
    color: #111111;
    border: 1px solid #f9a825;
    padding: 4px;
    font: 11pt "Segoe UI Emoji";
}
QPushButton:hover {
    background: #ffca28;
}
"""

CHAR_BUTTON_SELECTED = "#3d7dbe"
CHAR_BUTTON_SELECTED_TEXT = "#ffffff"
CHAR_BUTTON_SELECTED_BORDER = "2px inset #2f5f91"
CHAR_BUTTON_NORMAL = "#e8e8e8"
CHAR_BUTTON_NORMAL_TEXT = "#222222"
CHAR_BUTTON_NORMAL_BORDER = "2px outset #bdbdbd"

DELETE_BUTTON_STYLE = "QPushButton { color: #c62828; border: none; background: transparent; }"

CARD_DISABLED_BG = "#2a2a2a"
CARD_DISABLED_FG = "#999999"
CARD_ENABLED_BG = "#f0f0f0"
CARD_ENABLED_FG = "#333333"
CARD_DISABLED_STATE_FG = "#c62828"
CARD_ENABLED_STATE_FG = "#2e7d32"


def char_button_style(selected: bool) -> str:
    if selected:
        return f"QToolButton {{ background: {CHAR_BUTTON_SELECTED}; color: {CHAR_BUTTON_SELECTED_TEXT}; border: {CHAR_BUTTON_SELECTED_BORDER}; }}"
    return f"QToolButton {{ background: {CHAR_BUTTON_NORMAL}; color: {CHAR_BUTTON_NORMAL_TEXT}; border: {CHAR_BUTTON_NORMAL_BORDER}; }}"


def mod_card_style(disabled: bool) -> str:
    bg = CARD_DISABLED_BG if disabled else CARD_ENABLED_BG
    fg = CARD_DISABLED_FG if disabled else CARD_ENABLED_FG
    return f"""
ModCard {{
    background: {bg};
    border: 2px solid #b0b0b0;
}}
QLabel {{
    background: {bg};
    color: {fg};
}}
"""


def mod_state_style(disabled: bool) -> str:
    fg = CARD_DISABLED_STATE_FG if disabled else CARD_ENABLED_STATE_FG
    bg = CARD_DISABLED_BG if disabled else CARD_ENABLED_BG
    return f"color: {fg}; background: {bg};"
