"""把真实 MOD 目录里的 preview.png 抽成原型用的卡片预览图。

原型需要「像真的一样」的卡片，光有角色头像撑不起来 —— 真实卡片展示的是
MOD 自带的 preview.png（角色穿着该 MOD 的截图）。这里从指定目录按角色抽若干张，
缩到卡片尺寸，写进 web/public/previews（已 gitignore），同时生成一个静态清单
模块给前端 import，避免运行时再去请求 JSON。

目录通过命令行或环境变量传入，代码里不写死本机路径：

    uv run python tools/sync_web_previews.py --src "E:\\XXMI Launcher\\WWMI\\Mods\\ModList"
    # 或
    set MOD_MANAGER_WWMI=E:\\XXMI Launcher\\WWMI\\Mods\\ModList

ZMD（终末地）没有对应的 MOD 目录，前端对该游戏使用角色头像兜底。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "web" / "public" / "previews"
MANIFEST = ROOT / "web" / "src" / "data" / "previews.generated.js"

# 目录名命中这些词的 MOD 不抽取：预览图内容不适合放进演示截图
SKIP_PATTERN = re.compile(r"nsfw|sexy|lewd|nude|naked|topless|hentai|adult", re.I)

MAX_PER_CHAR = 12
TARGET_WIDTH = 420
QUALITY = 80

# 鸣朝：目录名有中文也有英文，中文的按下面这张表对到原型里的角色名
ENV_SOURCE = "MOD_MANAGER_WWMI"
CN_ALIAS = {
    "爱弥斯": "Aemeath",
    "奥古斯塔": "Augusta",
    "椿": "Camellya",
    "卡提西亚": "Cartethyia",
    "坎特雷拉": "Cantarella",
    "科莱塔": "Carlotta",
    "今汐": "Jinhsi",
    "尤诺": "Iuno",
    "守岸人": "Shorekeeper",
    "秧秧_玄翎": "YangYang",
    "长离": "Changli",
}

# 原型 data.js 里出现的鸣朝角色名（顺序无关）
MC_NAMES = [
    "Aemeath", "Augusta", "Baizhi", "Brant", "Calcharo", "Camellya",
    "Cantarella", "Carlotta", "Cartethyia", "Changli", "Chisa", "Chixia",
    "Ciaccona", "Danjin", "Encore", "Galbrena", "Iuno", "Jianxin", "Jinhsi",
    "Jiyan", "Lingyang", "Lumi", "Lupa", "Mortefi", "Phoebe", "Phrolova",
    "Qiuyuan", "Roccia", "Rover Female", "Sanhua", "Shorekeeper", "Taoqi",
    "Verina", "Xiangli", "YangYang", "Yinlin", "Youhu", "Yuanwu", "Zani",
    "Zhezhi",
]


def slugify(name: str) -> str:
    out = []
    for ch in name.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in " -_":
            out.append("-")
    return "".join(out).strip("-").replace("--", "-")


def convert(src: Path, dst: Path) -> bool:
    try:
        with Image.open(src) as im:
            im = im.convert("RGB")
            w, h = im.size
            if w > TARGET_WIDTH:
                im = im.resize((TARGET_WIDTH, round(h * TARGET_WIDTH / w)), Image.LANCZOS)
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, "JPEG", quality=QUALITY, optimize=True)
        return True
    except Exception as exc:  # pragma: no cover - 仅脚本用
        print(f"  [skip] {src.name}: {exc}")
        return False


def resolve_source(argv: list[str]) -> Path | None:
    """--src 优先，其次环境变量 MOD_MANAGER_WWMI。"""
    for i, arg in enumerate(argv):
        if arg == "--src" and i + 1 < len(argv):
            return Path(argv[i + 1]).expanduser()
    env = os.environ.get(ENV_SOURCE)
    return Path(env).expanduser() if env else None


def main() -> int:
    source = resolve_source(sys.argv[1:])
    if source is None:
        print("[x] 没指定 MOD 目录。请用 --src <路径>，或设置环境变量 " + ENV_SOURCE)
        print('    例：uv run python tools/sync_web_previews.py --src "E:\\XXMI Launcher\\WWMI\\Mods\\ModList"')
        return 1
    if not source.is_dir():
        print(f"[x] 目录不存在：{source}")
        return 1

    by_lower = {n.lower(): n for n in MC_NAMES}
    manifest: dict[str, dict[str, list[dict]]] = {"mc": {}}
    total = 0

    # 同一个角色可能同时存在中文名与英文名两个目录（例如 秧秧_玄翎 / Yangyang），
    # 先全部收集再统一编号，避免后一次覆盖前一次。
    candidates: dict[str, list[Path]] = {}
    for folder in sorted(source.iterdir()):
        if not folder.is_dir():
            continue
        real_name = CN_ALIAS.get(folder.name, folder.name)
        name = by_lower.get(real_name.lower())
        if not name:
            continue
        mods = [d for d in folder.iterdir() if d.is_dir()]
        # 启用的排前面，视觉上更接近真实使用状态
        mods.sort(key=lambda d: (d.name.upper().startswith("DISABLED"), d.name.lower()))
        for mod in mods:
            if SKIP_PATTERN.search(mod.name):
                continue
            png = mod / "preview.png"
            if png.is_file():
                candidates.setdefault(name, []).append(png)

    for name, pngs in candidates.items():
        refs = []
        for src in pngs:
            if len(refs) >= MAX_PER_CHAR:
                break
            idx = len(refs) + 1
            rel = f"previews/mc/{slugify(name)}-{idx}.jpg"
            if not convert(src, OUT_DIR / "mc" / f"{slugify(name)}-{idx}.jpg"):
                continue
            folder = src.parent.name
            display = folder[len("DISABLED ") :].strip() if folder.upper().startswith("DISABLED ") else folder
            refs.append({
                "name": display,
                "preview": rel,
                "enabled": not folder.upper().startswith("DISABLED"),
            })
        if refs:
            manifest["mc"][name] = refs
            total += len(refs)
            print(f"[+] {name}: {len(refs)} 张")

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(manifest, ensure_ascii=False, indent=2)
    MANIFEST.write_text(
        "// 自动生成，请勿手改。重新生成: uv run python tools/sync_web_previews.py\n"
        f"export default {body}\n",
        encoding="utf-8",
    )

    size = sum(p.stat().st_size for p in OUT_DIR.rglob("*.jpg"))
    print(f"\n共 {total} 张预览图，{size / 1024 / 1024:.1f} MB -> {OUT_DIR}")
    print(f"清单 -> {MANIFEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
