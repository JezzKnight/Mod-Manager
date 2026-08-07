from __future__ import annotations

import os
import shutil
import subprocess
import zipfile

ARCHIVE_EXTS = {".7z", ".zip", ".rar"}


def _find_rar_tool() -> str | None:
    """Locate a CLI tool able to extract .rar archives (UnRAR / WinRAR / 7-Zip)."""
    for name in ("unrar", "winrar", "7z"):
        exe = shutil.which(name)
        if exe:
            return exe
    bases = [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    ]
    for base in bases:
        for rel in (r"WinRAR\UnRAR.exe", r"WinRAR\WinRAR.exe", r"7-Zip\7z.exe"):
            exe = os.path.join(base, rel)
            if os.path.isfile(exe):
                return exe
    return None


def _rar_command(archive_path: str, dest_dir: str) -> list[str]:
    exe = _find_rar_tool()
    if not exe:
        raise FileNotFoundError("未找到可用的解压工具（UnRAR / WinRAR / 7-Zip）")
    base = os.path.basename(exe).lower()
    if base.startswith("7z"):
        # -o<path> must be a single argv element with no space after -o
        return [exe, "x", "-y", f"-o{dest_dir}", archive_path]
    if base.startswith("unrar"):
        return [exe, "x", "-y", archive_path, dest_dir]
    # WinRAR.exe
    return [exe, "x", "-o+", "-y", archive_path, dest_dir]


def _extract_zip(archive_path: str, dest_dir: str) -> None:
    """Extract a zip, retrying with GBK filenames for Chinese Windows-made archives.

    Such archives store filenames in GBK without the UTF-8 flag, so decoding them
    as UTF-8 raises UnicodeDecodeError while the archive is being opened.
    """
    try:
        with zipfile.ZipFile(archive_path, "r", metadata_encoding="utf-8") as zf:
            zf.extractall(dest_dir)
    except UnicodeDecodeError:
        with zipfile.ZipFile(archive_path, "r", metadata_encoding="gbk") as zf:
            zf.extractall(dest_dir)


def extract_archive(archive_path: str, dest_dir: str) -> None:
    """Extract a .7z / .zip / .rar archive into dest_dir (created if missing)."""
    ext = os.path.splitext(archive_path)[1].lower()
    if ext not in ARCHIVE_EXTS:
        raise ValueError(f"不支持的文件类型: {ext or '(无扩展名)'}")
    os.makedirs(dest_dir, exist_ok=True)

    if ext == ".7z":
        import py7zr

        with py7zr.SevenZipFile(archive_path, "r") as sz:
            sz.extractall(dest_dir)
    elif ext == ".rar":
        cmd = _rar_command(archive_path, dest_dir)
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    else:
        _extract_zip(archive_path, dest_dir)
