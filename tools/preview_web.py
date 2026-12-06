"""pywebview 外壳：把 web/dist 跑起来，并把真实数据通过 JS API 交给前端。

和上一版（只加载静态产物）的区别：这一版会起一个本地 HTTP 服务，
``/fs?p=<绝对路径>`` 用来回传本机的图片（角色头像、MOD 的 preview.png），
只有「配置里的游戏目录」和 ``resources/`` 下的文件会被放行。

启动::

    cd web && npm run build
    uv run python tools\\preview_web.py
"""

from __future__ import annotations

import base64
import binascii
import json
import mimetypes
import os
import sys
import threading
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
INDEX = DIST / "index.html"
RESOURCES = ROOT / "resources"

sys.path.insert(0, str(ROOT / "src"))

from mod_manager.config.constants import GAME_NAMES, REFRESH_POLL_MS  # noqa: E402
from mod_manager.config.settings import ConfigService  # noqa: E402
from mod_manager.models.character import Character  # noqa: E402
from mod_manager.models.mod_entry import ModEntry  # noqa: E402
from mod_manager.services.mod_service import ModService  # noqa: E402
from mod_manager.services.refresh_service import RefreshService  # noqa: E402
from mod_manager.utils.filesystem import (  # noqa: E402
    find_preview_image,
    is_dir,
    safe_listdir,
)
from mod_manager.utils.paths import character_icon_path  # noqa: E402


# ----------------------------------------------------------------------
# 本地文件服务
# ----------------------------------------------------------------------

_allowed_roots: list[str] = []
_api: "Api | None" = None


def _inside(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([os.path.abspath(path), os.path.abspath(root)]) == os.path.abspath(root)
    except ValueError:  # 不同盘符
        return False


class _Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/fs?"):
            self._serve_file()
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        """REST 兜底：没有 pywebview 时（例如无头截图）前端也能拿到真实数据。"""
        if not self.path.startswith("/api/") or _api is None:
            self.send_error(404, "not found")
            return
        name = self.path[len("/api/") :]
        method = getattr(_api, name, None)
        if not callable(method) or name.startswith("_"):
            self.send_error(404, "no such api")
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            result = method(**payload)
        except Exception as exc:  # 把异常回给前端，方便定位
            result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        body = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self) -> None:
        query = urllib.parse.urlparse(self.path).query
        raw = urllib.parse.parse_qs(query).get("p", [""])[0]
        target = os.path.abspath(raw)
        if not raw or not any(_inside(target, root) for root in _allowed_roots):
            self.send_error(403, "forbidden")
            return
        if not os.path.isfile(target):
            self.send_error(404, "not found")
            return
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        try:
            with open(target, "rb") as f:
                data = f.read()
        except OSError:
            self.send_error(500, "read failed")
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=60")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args) -> None:  # 不要往控制台刷日志
        pass


def _file_url(path: str | None) -> str | None:
    if not path or not os.path.isfile(path):
        return None
    return "/fs?p=" + urllib.parse.quote(os.path.abspath(path), safe="")


# ----------------------------------------------------------------------
# JS API
# ----------------------------------------------------------------------


class Api:
    def __init__(self, overrides: dict[str, str] | None = None) -> None:
        # --root 游戏=路径 只影响本次会话，不写回用户配置
        self._overrides = {k: os.path.abspath(v) for k, v in (overrides or {}).items()}
        self.config = ConfigService()
        self.mod_service = ModService()
        self.refresh_service = RefreshService()
        self.refresh_service.configure(**self.config.load_auto_refresh())
        self._stop = threading.Event()
        threading.Thread(target=self._poll_loop, daemon=True).start()

    # -- 后台：驱动「切回游戏时补发刷新键」 ---------------------------------

    def _poll_loop(self) -> None:
        while not self._stop.wait(REFRESH_POLL_MS / 1000):
            try:
                if self.refresh_service.poll():
                    print("[refresh] 已发送刷新键")
            except Exception as exc:  # 轮询线程不能死
                print(f"[refresh] poll 失败: {exc}")

    # -- 路径 ---------------------------------------------------------------

    def _game_root(self, game: str) -> str:
        return self._overrides.get(game) or self.config.get_game_folder(game)

    def _character_dir(self, game: str, character: str) -> str:
        return os.path.join(self._game_root(game), character)

    def _character(self, game: str, name: str) -> Character:
        return Character(
            name=name,
            path=self._character_dir(game, name),
            icon_path=character_icon_path(name, game),
        )

    def _find_mod(self, game: str, character: str, folder: str) -> ModEntry | None:
        char_dir = self._character_dir(game, character)
        target = os.path.join(char_dir, folder)
        if not _inside(target, char_dir) or not is_dir(target):
            return None
        for mod in self.mod_service.list_mods(self._character(game, character)):
            if mod.folder_name == folder:
                return mod
        return None

    @staticmethod
    def _mod_payload(mod: ModEntry) -> dict:
        return {
            "folder": mod.folder_name,
            "name": mod.display_name,
            "disabled": mod.disabled,
            "preview": _file_url(mod.preview_path),
            "fromParent": bool(
                mod.preview_path
                and os.path.basename(os.path.dirname(mod.preview_path)) != mod.folder_name
            ),
        }

    # -- 给前端的数据 -------------------------------------------------------

    def refresh_allowed_roots(self) -> None:
        global _allowed_roots
        roots = [self._game_root(name) for name in GAME_NAMES if self._game_root(name)]
        roots.append(str(RESOURCES))
        _allowed_roots = roots

    def bootstrap(self) -> dict:
        self.refresh_allowed_roots()
        games = []
        for name in GAME_NAMES:
            chars = self.characters(name)
            games.append({
                "name": name,
                "folder": self._game_root(name),
                "count": len(chars),
            })
        configured = [g["name"] for g in games if g["folder"]]
        print(f"[api] bootstrap: 已配置的游戏 = {configured or '（无）'}")
        return {"games": games, "active": self.config.load_active_game()}

    def characters(self, game: str) -> list[dict]:
        root = self._game_root(game)
        if not root or not is_dir(root):
            return []
        hidden = self.config.load_hidden_characters(game)
        out = []
        for name in safe_listdir(root):
            path = os.path.join(root, name)
            if not is_dir(path) or name in hidden:
                continue
            out.append({
                "name": name,
                "icon": _file_url(character_icon_path(name, game)),
                "count": len(self.mod_service.list_mods(self._character(game, name))),
            })
        return out

    def mods(self, game: str, character: str) -> list[dict]:
        char_dir = self._character_dir(game, character)
        if not character or not is_dir(char_dir):
            return []
        return [
            self._mod_payload(m)
            for m in self.mod_service.list_mods(self._character(game, character))
        ]

    def toggle(self, game: str, character: str, folder: str) -> dict:
        mod = self._find_mod(game, character, folder)
        if mod is None:
            return {"ok": False, "error": "找不到该 MOD"}
        try:
            self.mod_service.toggle_mod(mod)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        self.config.save_active_game(game)
        queued = self.refresh_service.request(game)
        print(f"[api] 切换 {character} / {folder} → queued={queued}")
        return {"ok": True, "queued": queued, "mods": self.mods(game, character)}

    def import_preview(self, game: str, character: str, folder: str, data_url: str) -> dict:
        """把前端选好的图片写成该 MOD 目录下的 preview.png（与 Qt 版一致）。"""
        mod = self._find_mod(game, character, folder)
        if mod is None:
            return {"ok": False, "error": "找不到该 MOD"}
        try:
            _, _, payload = data_url.partition(",")
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError):
            return {"ok": False, "error": "图片数据无法解析"}
        if not raw:
            return {"ok": False, "error": "图片为空"}
        dest = os.path.join(mod.path, "preview.png")
        try:
            with open(dest, "wb") as f:
                f.write(raw)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        print(f"[api] 导入预览图 → {dest}（{len(raw)} 字节）")
        return {"ok": True, "preview": _file_url(dest)}

    def reveal(self, game: str, character: str, folder: str) -> None:
        """在资源管理器里定位该 MOD 文件夹。"""
        mod = self._find_mod(game, character, folder)
        if mod is None:
            return
        import subprocess

        subprocess.Popen(["explorer", "/select,", os.path.normpath(mod.path)])


# ----------------------------------------------------------------------
# 入口
# ----------------------------------------------------------------------


def _start_server(port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _parse_overrides(argv: list[str]) -> dict[str, str]:
    """`--root 鸣朝="E:\\XXMI Launcher\\WWMI\\Mods\\ModList"`（可重复）只覆盖本次会话。"""
    out: dict[str, str] = {}
    for i, arg in enumerate(argv):
        if arg == "--root" and i + 1 < len(argv):
            spec = argv[i + 1]
            if "=" in spec:
                name, path = spec.split("=", 1)
                out[name.strip()] = path.strip()
            else:
                print(f"[!] --root 需要 游戏=路径 的形式，忽略：{spec}")
    return out


def main() -> int:
    global _api

    overrides = _parse_overrides(sys.argv)

    if "--serve-only" in sys.argv:
        # 只起 HTTP 服务（含 /api REST 兜底），不开窗口：供无头截图 / 调试用
        port = 8765
        idx = sys.argv.index("--serve-only")
        if len(sys.argv) > idx + 1 and sys.argv[idx + 1].isdigit():
            port = int(sys.argv[idx + 1])
        _api = Api(overrides)
        _api.refresh_allowed_roots()
        _start_server(port)
        print(f"[serve] http://127.0.0.1:{port}/index.html?http=1")
        for name, path in overrides.items():
            print(f"[serve] 目录覆盖 {name} → {path}")
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
        return 0

    if not INDEX.is_file():
        print(f"[x] 找不到 {INDEX}")
        print("    先在 web/ 下构建：cd web && npm run build")
        return 1

    _api = Api(overrides)
    _api.refresh_allowed_roots()

    server = _start_server()
    port = server.server_address[1]

    import webview  # 延迟导入：没装 pywebview 时也能给出友好提示

    webview.create_window(
        "MOD Manager",
        url=f"http://127.0.0.1:{port}/index.html",
        width=1360,
        height=840,
        min_size=(1080, 680),
        background_color="#fafafa",
        js_api=_api,
    )
    webview.start()
    server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
