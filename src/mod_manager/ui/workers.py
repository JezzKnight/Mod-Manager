from __future__ import annotations

import os

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QPixmap

from ..services.mod_service import ModService
from ..utils.archives import extract_archive


class PreviewLoader(QThread):
    preview_ready = Signal(int, QPixmap)

    def __init__(self, paths: list[tuple[int, str | None]], parent=None) -> None:
        super().__init__(parent)
        self._paths = paths

    def run(self) -> None:
        for idx, path in self._paths:
            if path is None:
                continue
            pix = QPixmap(path)
            if not pix.isNull():
                self.preview_ready.emit(idx, pix)
            self.msleep(3)


class ExtractWorker(QThread):
    progress = Signal(str)    # status message
    finished = Signal()       # all done
    error = Signal(str)       # error message

    def __init__(self, paths: list[str], parent=None) -> None:
        super().__init__(parent)
        self._paths = paths

    def run(self) -> None:
        for file_path in self._paths:
            repo_dir = os.path.dirname(file_path)
            base = os.path.splitext(os.path.basename(file_path))[0]
            dest_dir = os.path.join(repo_dir, base)
            if os.path.exists(dest_dir):
                self.error.emit(f"已存在同名文件夹: {base}")
                continue
            os.makedirs(dest_dir)
            try:
                extract_archive(file_path, dest_dir)
                self.progress.emit(f"解压完成: {os.path.basename(file_path)}")
            except Exception as exc:
                self.error.emit(f"解压失败: {os.path.basename(file_path)} - {exc}")
        self.finished.emit()


class ModImportWorker(QThread):
    progress = Signal(str)    # per-archive success message
    error = Signal(str)       # per-archive skip/failure message
    finished = Signal()       # all done

    def __init__(self, character, archive_paths: list[str], parent=None) -> None:
        super().__init__(parent)
        self._character = character
        self._paths = list(archive_paths)

    def run(self) -> None:
        service = ModService()
        for path in self._paths:
            msg = service.extract_single_archive(self._character, path)
            if msg is None:
                self.progress.emit(f"导入成功: {os.path.basename(path)}")
            else:
                self.error.emit(msg)
        self.finished.emit()
