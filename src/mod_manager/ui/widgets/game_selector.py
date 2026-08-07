from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget

from qfluentwidgets import PillPushButton


class GameSelector(QWidget):
    """A row of uniform pill buttons for switching games.

    Unlike SegmentedWidget (which stretches every segment to fill a fixed width),
    each button keeps the same fixed width and the bar is sized to its content,
    so the bar extends to the right as more games are enabled.
    """

    game_selected = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._buttons: dict[str, PillPushButton] = {}
        self._names: tuple[str, ...] = ()

    def set_games(self, names: tuple[str, ...]) -> None:
        for btn in self._buttons.values():
            self._layout.removeWidget(btn)
            btn.deleteLater()
        self._buttons.clear()
        self._names = tuple(names)
        if not names:
            return

        # All options share one width: the widest label + padding.
        font_metrics = self.fontMetrics()
        width = max(font_metrics.horizontalAdvance(n) for n in names) + 48
        width = max(width, 80)

        for name in names:
            btn = PillPushButton(name, self)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setFixedWidth(width)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, n=name: self.game_selected.emit(n))
            self._layout.addWidget(btn)
            self._buttons[name] = btn

        self.set_active_game(names[0])

    def set_active_game(self, name: str) -> None:
        for btn_name, btn in self._buttons.items():
            btn.blockSignals(True)
            btn.setChecked(btn_name == name)
            btn.blockSignals(False)
