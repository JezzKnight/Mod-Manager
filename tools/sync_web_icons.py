"""把 resources/icons 下各游戏的角色头像同步到 web/public/icons。

原型阶段让 Web 端能直接用 `icons/<游戏>/<名称>.png` 引用；
正式接入 pywebview 后改成由后端把本地文件路径喂给前端即可。
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "icons"
DST = ROOT / "web" / "public" / "icons"
GAME_DIRS = ("ZMD", "MC", "ZZZ")


def sync() -> int:
    if not SRC.is_dir():
        print(f"[x] 源目录不存在: {SRC}")
        return 1

    copied = 0
    for game in GAME_DIRS:
        src_dir = SRC / game
        if not src_dir.is_dir():
            continue
        dst_dir = DST / game
        if dst_dir.is_dir():
            shutil.rmtree(dst_dir, ignore_errors=True)
        dst_dir.mkdir(parents=True, exist_ok=True)
        for png in src_dir.glob("*.png"):
            shutil.copy2(png, dst_dir / png.name)
            copied += 1
        print(f"[+] {game}: {len(list(src_dir.glob('*.png')))} 张")

    print(f"共同步 {copied} 张 -> {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(sync())
