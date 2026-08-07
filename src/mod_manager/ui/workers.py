from __future__ import annotations

import os
import subprocess
import zipfile

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QPixmap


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

    @staticmethod
    def _find_winrar() -> str | None:
        import shutil
        for name in ("winrar", "WinRAR", "rar", "unrar"):
            if shutil.which(name):
                return name
        for base in (os.environ.get("ProgramFiles", "C:\\Program Files"),
                     os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")):
            exe = os.path.join(base, "WinRAR", "WinRAR.exe")
            if os.path.isfile(exe):
                return exe
        return None

    def run(self) -> None:
        for file_path in self._paths:
            repo_dir = os.path.dirname(file_path)
            base = os.path.splitext(os.path.basename(file_path))[0]
            dest_dir = os.path.join(repo_dir, base)
            if os.path.exists(dest_dir):
                self.error.emit(f"已存在同名文件夹: {base}")
                continue
            os.makedirs(dest_dir)
            ext = os.path.splitext(file_path)[1].lower()
            try:
                if ext == ".7z":
                    import py7zr
                    with py7zr.SevenZipFile(file_path, "r") as sz:
                        sz.extractall(dest_dir)
                elif ext == ".rar":
                    rar_exe = self._find_winrar()
                    if not rar_exe:
                        raise FileNotFoundError("WinRAR not found")
                    subprocess.run(
                        [rar_exe, "x", "-o+", file_path, dest_dir],
                        check=True, capture_output=True, text=True,
                    )
                else:
                    with zipfile.ZipFile(file_path, "r") as zf:
                        zf.extractall(dest_dir)
                self.progress.emit(f"解压完成: {os.path.basename(file_path)}")
            except Exception as exc:
                self.error.emit(f"解压失败: {os.path.basename(file_path)} - {exc}")
        self.finished.emit()
