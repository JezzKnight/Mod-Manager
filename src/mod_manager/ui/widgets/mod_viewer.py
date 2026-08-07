from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QPainter
from PySide6.QtWidgets import QScrollBar, QStyle, QStyleOptionSlider

from qfluentwidgets import FluentIcon, FlowLayout, PrimaryPushButton, ScrollArea, ToolButton, qconfig
from qfluentwidgets.common.style_sheet import isDarkTheme

from ...utils.archives import ARCHIVE_EXTS
from ...utils.ini_parser import parse_shortcuts
from ..workers import PreviewLoader

GRID_CARD_W = 250
GRID_CARD_H = 310


class _ClickableLabel(QLabel):
    def __init__(self, entry, edit_signal: Signal) -> None:
        super().__init__(entry.key)
        self._entry = entry
        self._edit_signal = edit_signal
        self.setCursor(Qt.PointingHandCursor)
        dark = isDarkTheme()
        self.setStyleSheet(
            f"color: {'#64b5f6' if dark else '#1565c0'}; border: none; background: transparent; font-family: monospace; font-size: 14px;"
        )

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._entry.raw_key:
            self._edit_signal.emit(self._entry)
        super().mousePressEvent(event)


class _ShortcutScrollBar(QScrollBar):
    def __init__(self, parent=None):
        super().__init__(Qt.Vertical, parent)
        self.setSingleStep(20)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        handle = self.style().subControlRect(
            QStyle.CC_ScrollBar, opt, QStyle.SC_ScrollBarSlider, self
        )
        if not handle.isValid():
            return
        if self.underMouse() or self.isSliderDown():
            alpha = 100
        else:
            alpha = 45
        p.setBrush(QColor(255, 255, 255, alpha))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(handle.adjusted(1, 2, -1, -2), 4, 4)


class _GridCard(QFrame):
    mod_clicked = Signal(object)
    right_clicked = Signal(object)

    def __init__(self, mod) -> None:
        super().__init__()
        self._mod = mod
        self.setFixedSize(GRID_CARD_W, GRID_CARD_H)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setStyleSheet("border: none; background: transparent;")
        self._preview_label.setText(mod.display_name[0].upper())
        layout.addWidget(self._preview_label, 1, Qt.AlignCenter)

        self._name_label = QLabel(mod.display_name)
        self._name_label.setAlignment(Qt.AlignCenter)
        self._name_label.setWordWrap(True)
        self._name_label.setFixedHeight(32)
        layout.addWidget(self._name_label)

        self._apply_theme()
        self._apply_border()
        qconfig.themeChanged.connect(self._apply_theme)

    def set_grid_pixmap(self, pix: QPixmap) -> None:
        if not pix.isNull():
            self._preview_label.setPixmap(pix.scaled(GRID_CARD_W - 32, GRID_CARD_H - 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self._preview_label.setText("")

    def _apply_border(self) -> None:
        dark = isDarkTheme()
        bg = '#2a2a2a' if dark else '#fafafa'
        border = '#3a3a3a' if dark else '#e0e0e0'
        if not self._mod.disabled:
            self.setStyleSheet(
                f"_GridCard {{ background: {bg}; border: 2px solid #66bb6a; border-radius: 8px; }}"
            )
        else:
            self.setStyleSheet(
                f"_GridCard {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; }}"
            )

    def _apply_theme(self) -> None:
        dark = isDarkTheme()
        color = '#ffffff' if dark else '#333333'
        self._name_label.setStyleSheet(f"color: {color}; border: none; background: transparent;")
        self._preview_label.setStyleSheet(f"color: {color}; border: none; background: transparent;")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.mod_clicked.emit(self._mod)
        elif event.button() == Qt.RightButton:
            self.right_clicked.emit(self._mod)
        super().mousePressEvent(event)


class _DropPreviewArea(QWidget):
    file_dropped = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(300)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)

        self._icon = QLabel("📁")
        self._icon.setAlignment(Qt.AlignCenter)
        self._icon.setStyleSheet("font-size: 36px; border: none; background: transparent;")
        layout.addWidget(self._icon)

        self._hint = QLabel("拖拽预览图片到此处\n或点击选择文件")
        self._hint.setAlignment(Qt.AlignCenter)
        self._hint.setStyleSheet("font-size: 12px; border: none; background: transparent;")
        layout.addWidget(self._hint)

        self._apply_theme()
        qconfig.themeChanged.connect(self._apply_theme)

    def _apply_theme(self) -> None:
        dark = isDarkTheme()
        self.setStyleSheet(
            f"_DropPreviewArea {{"
            f"  border: 2px dashed {'#666666' if dark else '#c0c0c0'};"
            f"  border-radius: 12px;"
            f"  background: {'rgba(255,255,255,0.03)' if dark else 'rgba(0,0,0,0.03)'};"
            f"}}"
            f"_DropPreviewArea:hover {{"
            f"  border-color: #0078d4;"
            f"  background: {'rgba(0,120,212,0.08)' if dark else 'rgba(0,120,212,0.05)'};"
            f"}}"
        )
        self._hint.setStyleSheet(
            f"color: {'#aaaaaa' if dark else '#888888'}; font-size: 12px; border: none; background: transparent;"
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.file_dropped.emit(path)


class _PreviewImportDialog(QWidget):
    """Dialog for importing a mod preview via file pick, drag-drop, or clipboard."""
    confirmed = Signal(str)

    def __init__(self, mod, parent=None) -> None:
        super().__init__(parent, Qt.Window | Qt.FramelessWindowHint | Qt.Dialog)
        self._mod = mod
        self._saved_path = None
        self._drag_pos = None
        self.setMinimumSize(550, 470)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._apply_dialog_theme()
        qconfig.themeChanged.connect(self._apply_dialog_theme)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(4)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.addStretch()
        close_btn = ToolButton(FluentIcon.CLOSE, self)
        close_btn.setToolTip('Close')
        close_btn.clicked.connect(self.close)
        top_bar.addWidget(close_btn)
        root.addLayout(top_bar)

        self._preview = _DropPreviewArea()
        self._preview.file_dropped.connect(self._on_file)
        self._preview.mousePressEvent = self._on_preview_click
        if mod.preview_path:
            pix = QPixmap(mod.preview_path)
            if not pix.isNull():
                self._preview._icon.hide()
                self._preview._hint.setPixmap(pix.scaled(400, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        root.addWidget(self._preview, 1)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 4, 0, 0)
        bottom.addStretch()
        self._paste_btn = ToolButton(FluentIcon.PASTE, self)
        self._paste_btn.setToolTip('Paste from clipboard')
        self._paste_btn.clicked.connect(self._on_paste)
        bottom.addWidget(self._paste_btn)
        bottom.addSpacing(12)
        confirm_btn = ToolButton(FluentIcon.ACCEPT, self)
        confirm_btn.setToolTip('Confirm')
        confirm_btn.clicked.connect(self._on_confirm)
        bottom.addWidget(confirm_btn)
        root.addLayout(bottom)

    def _apply_dialog_theme(self) -> None:
        dark = isDarkTheme()
        self._bg = QColor('#1e1e1e') if dark else QColor('#f5f5f5')
        self._border = QColor('#555') if dark else QColor('#bbb')
        self.setStyleSheet("QToolButton { background: transparent; }")

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(2, 2, -2, -2)
        p.setBrush(self._bg)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(r, 12, 12)
        p.setPen(self._border)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 12, 12)
        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None:
            delta = event.globalPosition().toPoint() - self._drag_pos
            self.move(self.pos() + delta)
            self._drag_pos = event.globalPosition().toPoint()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def _on_preview_click(self, event) -> None:
        if event.button() != Qt.LeftButton:
            return
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, 'Select Preview', '', 'Images (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*.*)'
        )
        if path:
            self._set_image(path)

    def _on_file(self, path: str) -> None:
        self._set_image(path)

    def _on_paste(self) -> None:
        from PySide6.QtWidgets import QApplication
        import tempfile, os
        clipboard = QApplication.clipboard()
        pix = clipboard.pixmap()
        if pix.isNull():
            img = clipboard.image()
            if not img.isNull():
                pix = QPixmap.fromImage(img)
        if not pix.isNull():
            tmp = os.path.join(tempfile.gettempdir(), 'mm_preview_paste.png')
            pix.save(tmp, 'PNG')
            self._set_image(tmp)

    def _set_image(self, path: str) -> None:
        pix = QPixmap(path)
        if not pix.isNull():
            self._preview._icon.hide()
            self._preview._hint.setPixmap(pix.scaled(400, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self._saved_path = path

    def _on_confirm(self) -> None:
        if self._saved_path:
            self.confirmed.emit(self._saved_path)
        self.close()

class ModViewer(QWidget):
    """Grid-only mod viewer with shortcut panel on the left.
    Click a card to toggle enable/disable. Green border = enabled.
    Shortcuts shown when exactly 1 mod is enabled."""

    grid_mod_clicked = Signal(object)      # ModEntry — toggle enable/disable
    add_mod_clicked = Signal()             # Add Mod button
    refresh_clicked = Signal()             # Refresh button
    open_folder_requested = Signal()       # Open current character's mod folder in Explorer
    delete_mod_requested = Signal()        # Delete the single enabled mod
    shortcut_edit_requested = Signal(object)  # ShortcutEntry — edit request
    preview_import_requested = Signal(object)  # ModEntry — right-click import preview
    archive_dropped = Signal(list)         # list[str] — dropped archive paths

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._mods: list = []
        self._shortcut_cache: dict[str, list] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        # --- Toolbar ---
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 4)
        toolbar.addStretch()
        self.add_mod_btn = PrimaryPushButton(FluentIcon.ADD, "Add Mod")
        self.add_mod_btn.clicked.connect(self.add_mod_clicked.emit)
        toolbar.addWidget(self.add_mod_btn)
        self.folder_btn = ToolButton(FluentIcon.FOLDER, self)
        self.folder_btn.setToolTip("打开角色 MOD 文件夹")
        self.folder_btn.clicked.connect(self.open_folder_requested.emit)
        toolbar.addWidget(self.folder_btn)
        self.refresh_btn = ToolButton(FluentIcon.SYNC, self)
        self.refresh_btn.clicked.connect(self.refresh_clicked.emit)
        toolbar.addWidget(self.refresh_btn)
        self.delete_btn = ToolButton(FluentIcon.DELETE, self)
        self.delete_btn.setToolTip("删除当前启用的 MOD")
        self.delete_btn.clicked.connect(self.delete_mod_requested.emit)
        toolbar.addWidget(self.delete_btn)
        root.addLayout(toolbar)

        # --- Main: grid (left) + shortcut panel (right) ---
        body = QHBoxLayout()
        body.setSpacing(8)

        # Right: grid
        grid_scroll = ScrollArea(self)
        grid_scroll.setWidgetResizable(True)
        grid_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        grid_scroll.viewport().setStyleSheet("background: transparent;")
        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background: transparent;")
        self.grid_flow = FlowLayout(self.grid_container)
        grid_scroll.setWidget(self.grid_container)
        body.addWidget(grid_scroll, 1)

        # Right: shortcut panel
        self.shortcut_panel = QFrame()
        self.shortcut_panel.setFixedWidth(240)
        sp_layout = QVBoxLayout(self.shortcut_panel)
        sp_layout.setContentsMargins(0, 0, 0, 0)
        sp_layout.setSpacing(0)

        sp_header = QHBoxLayout()
        sp_header.setContentsMargins(12, 8, 8, 4)
        self.shortcut_header = QLabel("快捷键")
        sp_header.addWidget(self.shortcut_header)
        sp_header.addStretch()
        sp_layout.addLayout(sp_header)

        self.shortcut_list = QListWidget()
        self.shortcut_list.setFrameShape(QFrame.NoFrame)
        self.shortcut_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.shortcut_list.setVerticalScrollBar(_ShortcutScrollBar(self.shortcut_list))
        self.shortcut_list.setStyleSheet("background: transparent; border: none;")
        self.shortcut_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        sp_layout.addWidget(self.shortcut_list, 1)
        body.addWidget(self.shortcut_panel)

        self._apply_shortcut_theme()
        qconfig.themeChanged.connect(lambda: self._apply_shortcut_theme())

        root.addLayout(body, 1)

    def _apply_shortcut_theme(self) -> None:
        dark = isDarkTheme()
        self.shortcut_panel.setStyleSheet(
            f"background: {'#1e1e1e' if dark else '#f5f5f5'}; border-radius: 8px;"
        )
        self.shortcut_header.setStyleSheet(
            f"color: {'#ffffff' if dark else '#333333'}; font-size: 16px; font-weight: bold; border: none; background: transparent;"
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_mods(self, mods: list) -> None:
        self._mods = mods
        self._shortcut_cache.clear()
        self._rebuild_grid()
        self._update_shortcuts()

    def refresh_one_card(self, mods: list, idx: int) -> None:
        """Update a single card and shortcuts after toggle, no full rebuild."""
        self._mods = mods
        if 0 <= idx < len(self._grid_cards):
            self._grid_cards[idx]._mod = mods[idx]
            self._grid_cards[idx]._apply_border()
        self._update_shortcuts()

    # ------------------------------------------------------------------
    # Drag & drop (archive import)
    # ------------------------------------------------------------------

    def _archive_urls(self, mimeData) -> list[str]:
        if not mimeData.hasUrls():
            return []
        return [
            u.toLocalFile()
            for u in mimeData.urls()
            if u.isLocalFile() and os.path.splitext(u.toLocalFile())[1].lower() in ARCHIVE_EXTS
        ]

    def dragEnterEvent(self, event) -> None:
        if self._archive_urls(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if self._archive_urls(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        paths = [p for p in self._archive_urls(event.mimeData()) if os.path.isfile(p)]
        if paths:
            self.archive_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()

    # ------------------------------------------------------------------
    # Grid
    # ------------------------------------------------------------------

    def _rebuild_grid(self) -> None:
        while self.grid_flow.count():
            w = self.grid_flow.takeAt(0)
            if w:
                w.deleteLater()

        if hasattr(self, '_grid_loader') and self._grid_loader is not None:
            self._grid_loader.quit()
            self._grid_loader.wait()
            self._grid_loader = None

        self._grid_cards: list[_GridCard] = []
        preview_paths: list[tuple[int, str | None]] = []
        for i, m in enumerate(self._mods):
            card = _GridCard(m)
            card.mod_clicked.connect(self.grid_mod_clicked.emit)
            card.right_clicked.connect(self.preview_import_requested.emit)
            self._grid_cards.append(card)
            self.grid_flow.addWidget(card)
            if m.preview_path:
                preview_paths.append((i, m.preview_path))

        if preview_paths:
            self._grid_loader = PreviewLoader(preview_paths, self)
            self._grid_loader.preview_ready.connect(self._on_grid_preview_loaded)
            self._grid_loader.start()

    def _on_grid_preview_loaded(self, idx: int, pix: QPixmap) -> None:
        if idx < len(self._grid_cards):
            self._grid_cards[idx].set_grid_pixmap(pix)

    # ------------------------------------------------------------------
    # Shortcuts
    # ------------------------------------------------------------------

    def _update_shortcuts(self) -> None:
        self.shortcut_list.clear()
        enabled = [m for m in self._mods if not m.disabled]
        dark = isDarkTheme()
        hint_color = '#888888' if dark else '#999999'
        if len(enabled) == 0:
            self._add_hint_item("未启用任何 MOD", hint_color)
        elif len(enabled) == 1:
            self._populate_shortcuts(enabled[0])
        else:
            self._add_hint_item("多个 MOD 已启用\n快捷键展示失效", hint_color)

    def _add_hint_item(self, text: str, color: str) -> None:
        row = QWidget()
        row.setStyleSheet("background: transparent;")
        rl = QHBoxLayout(row)
        rl.setContentsMargins(12, 8, 12, 8)
        label = QLabel(text)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(f"color: {color}; border: none; background: transparent; font-size: 14px;")
        rl.addWidget(label)
        item = QListWidgetItem()
        item.setSizeHint(row.sizeHint())
        item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
        self.shortcut_list.addItem(item)
        self.shortcut_list.setItemWidget(item, row)

    def _populate_shortcuts(self, active) -> None:
        if active.path not in self._shortcut_cache:
            self._shortcut_cache[active.path] = parse_shortcuts(active.path)
        shortcuts = self._shortcut_cache[active.path]
        dark = isDarkTheme()
        for sc in shortcuts:
            row = QWidget()
            row.setStyleSheet("background: transparent;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 4, 10, 4)
            rl.setSpacing(8)

            label_w = QLabel(sc.label)
            label_w.setStyleSheet(f"color: {'#cccccc' if dark else '#555555'}; border: none; background: transparent; font-size: 14px;")
            rl.addWidget(label_w)
            rl.addStretch()
            key_w = _ClickableLabel(sc, self.shortcut_edit_requested)
            rl.addWidget(key_w)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.shortcut_list.addItem(item)
            self.shortcut_list.setItemWidget(item, row)
