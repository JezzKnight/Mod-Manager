#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 ``assets/icon.png`` 生成多尺寸 Windows 应用图标 ``assets/favicon.ico``。

用法
----
    uv run python tools/make_icon.py

更换应用图标的完整流程
----------------------
1. 把新图保存为 ``assets/icon.png``（建议正方形，1024×1024 或更大）
2. 运行 ``uv run python tools/make_icon.py``
3. 重新启动应用即可看到新的窗口/任务栏图标
   —— ``ui/main_window.py`` 通过 ``paths.window_icon_path()`` 读取它；
   打包时 ``MOD Manager.spec`` 也以 ``assets/favicon.ico`` 作为 exe 图标，
   因此开发运行与打包产物共用这一个文件，无需改动任何代码

说明
----
生成的 ICO 含 16/24/32/48/64/128/256 共 7 档尺寸，覆盖任务栏、
资源管理器各视图（小图标/中图标/大图标/超大图标）与 Alt+Tab 所需的分辨率。
图标源图若带透明通道会被保留。
"""

from __future__ import annotations

import os
import sys

from PIL import Image

SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def main() -> int:
    assets = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    src = os.path.join(assets, "icon.png")
    dst = os.path.join(assets, "favicon.ico")

    if not os.path.isfile(src):
        print("找不到源图：%s" % src)
        return 1

    img = Image.open(src)
    print("源图     : %s (%dx%d, %s)" % (src, img.width, img.height, img.mode))
    if img.width != img.height:
        print("警告：源图不是正方形，图标会被压扁或拉伸")

    img.convert("RGBA").save(dst, format="ICO", sizes=SIZES)

    got = sorted(tuple(s) for s in Image.open(dst).info.get("sizes", set()))
    print("已生成   : %s" % dst)
    print("含尺寸   : %s" % ", ".join(str(w) for w, _ in got))
    print("文件大小 : %d 字节" % os.path.getsize(dst))

    missing = [s for s in SIZES if s not in got]
    if missing:
        print("错误：缺少尺寸 %s" % missing)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
