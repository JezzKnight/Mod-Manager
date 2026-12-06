# CLAUDE.md

本文件为 Claude Code 在本仓库中工作时提供指引。

## 环境

项目使用 **uv** 管理 Python 版本、虚拟环境与依赖，分别锁定在 `.python-version`（Python 3.13）与 `uv.lock`。

```sh
# 首次使用或依赖变更后：创建 / 同步 .venv（含 dev 依赖）
uv sync

# 运行任何命令都用 uv run —— 它会自动使用 .venv，无需激活
uv run python run.py
```

不再使用 conda。历史文档中出现过的 `conda run -n Mod_Manager python ...` 一律对应替换为 `uv run python ...`。

## 常用命令

```sh
# 同步依赖（按 uv.lock 精确还原）
uv sync

# 开发运行
uv run python run.py
# 或使用已安装的入口脚本
uv run mod-manager

# 运行全部测试
uv run pytest tests/ -v

# 运行单个测试文件
uv run pytest tests/test_utils.py -v

# 打包（PyInstaller）
uv run pyinstaller "MOD Manager.spec" --noconfirm

# 升级依赖并重新锁定
uv lock --upgrade && uv sync
```

未配置任何 linter 或 formatter。测试使用原生 `pytest`（没有 tox / nox）。

注意：`pyproject.toml` 尚未配置 `[tool.pytest.ini_options]`，各测试模块靠自身的 `sys.path.insert(0, "src")` 定位源码包。

依赖声明的唯一来源是 `pyproject.toml`：运行期依赖在 `[project].dependencies`，开发依赖（`pytest`、`pyinstaller`）在 `[dependency-groups].dev`。`requirements.txt` 已删除、由 `uv.lock` 取代（需要时可用 `uv export --format requirements-txt` 导出）。

## 强制改动记录

任何修改代码的操作，Claude 都必须：

1. 先阅读：
   `./docs/version.md`

2. 更新：
   `./docs/version.md`

3. 内容要求：
   依据 `./docs/version.md` 的既有内容续写本次改动。必须清楚记录具体的改动日期、被改动的文件、改动内容、改动效果与改动原因。

4. 绝不能覆盖此前的记录。

5. 改动记录未更新之前，任务不算完成。

格式：

```md
## vX.Y.Z — 改动点一 + 改动点二 + ......

**日期**: 年-月-日

### 改动点一

- xxx

### 改动点二

- xxx
```

## 架构

这是一个 **PySide6 桌面应用**，界面使用 **PySide6-Fluent-Widgets**（qfluentwidgets）。主窗口为 `FluentWindow`，通过内建的 `NavigationInterface` 侧边栏进行页面导航。

### 分层概览

| 层 | 职责 |
|---|---|
| `config/` | 应用级常量（`constants.py`）与 JSON 配置持久化（`settings.py`） |
| `models/` | 不可变的 `@dataclass(frozen=True)` 数据对象：`Character`、`ModEntry`、`ImportResult`、`ShortcutEntry` |
| `services/` | 业务逻辑 —— `CharacterService` 与 `ModService`。无状态（静态方法或纯实例方法）。`ModService.toggle_mod()` 会直接重命名磁盘上的文件夹（增删 `"DISABLED "` 前缀）。 |
| `ui/` | 全部基于 qfluentwidgets 构建的 Qt 控件。`main_window.py` 是**唯一控制器**，持有全部状态、串联信号并委派给服务层。各页面均为 `QWidget` 子类。 |
| `utils/` | 文件系统、路径解析、INI 解析与解压的纯函数 —— 不依赖 Qt。 |

### Fluent 控件

界面使用 `FluentWindow`（侧边栏导航）、`GameSelector`（游戏切换）、`SettingCardGroup`（设置页）、`ModViewer`（MOD 展示：轮播 + 网格双视图）、`ExtractWorker` / `ModImportWorker`（后台解压）、`InfoBar`（通知）、`Dialog`（确认框）。

主题默认为浅色：`main.py` 不再强制设置主题，改由设置页的开关调用 `setTheme(Theme.DARK / Theme.LIGHT)`，用户选择会被 qfluentwidgets 持久化记忆。

### 数据流

1. 用户在设置页为每款游戏指定主文件夹 → 经 `ConfigService` 持久化到 `config/mod_manager_config.json`
2. `CharacterService` 扫描主文件夹下的子目录作为角色
3. `ModService` 把角色文件夹下的子目录列为 MOD；启用 / 禁用通过给文件夹增删 `"DISABLED "` 前缀实现
4. 角色头像位于 `resources/icons/<游戏子目录>/<名称>.png`（子目录映射见 `GAME_ICON_DIRS`）；预览图只识别 `preview.png`，在 MOD 文件夹内找不到时会回退到其父目录查找

### 关键文件

- `src/mod_manager/ui/main_window.py` —— 控制器 / 编排者；`FluentWindow` 子类，集中全部信号连接、状态（`active_game`、`characters`、`selected_character_name`）与页面刷新逻辑
- `src/mod_manager/ui/pages/` —— `HomePage`、`EditorPage`、`RepositoryPage`、`SettingsPage`，均为 `QWidget` 子类，界面在 `__init__` 中构建
- `src/mod_manager/ui/widgets/mod_viewer.py` —— `ModViewer`，MOD 展示的核心组件（轮播视图 + 网格视图 + 快捷键面板）
- `src/mod_manager/ui/widgets/game_selector.py` —— `GameSelector`，等宽胶囊式游戏切换条（取代了早期的 `SegmentedWidget`）
- `src/mod_manager/ui/widgets/mod_card.py` —— `ModCard(ElevatedCardWidget)`，自 v2.1.0 起已被 `ModViewer` 取代，当前**没有任何模块引用它**，属遗留代码
- `src/mod_manager/utils/filesystem.py` —— `find_preview_image()`、`display_mod_name()`、`toggle_mod_name()`、`parse_character_list()`
- `src/mod_manager/utils/archives.py` —— `extract_archive()`，zip / 7z / rar 的纯解压引擎（不依赖 Qt）
- `src/mod_manager/utils/paths.py` —— `base_dir()` 在开发模式下相对源码树解析，打包（PyInstaller）后改用 `sys.executable` 所在目录；`config_path()` 指向 `config/mod_manager_config.json`，并在该目录缺失时自动创建
- `src/mod_manager/utils/winapi.py` —— 纯 ctypes 的 Win32 封装：前台窗口的进程名、按进程名查找窗口、`SendInput` 注入按键；非 Windows 平台降级为空操作
- `src/mod_manager/services/refresh_service.py` —— `RefreshService`：切换 MOD 后触发 3DMigoto 重载。默认在游戏成为前台窗口时补发按键（不抢焦点），可选「立即刷新」模式（激活游戏窗口发键后再归还前台）
- `src/mod_manager/config/settings.py` —— `ConfigService` 读写 `config/mod_manager_config.json` 中的多游戏路径等配置
- `tools/make_icon.py` —— 由 `assets/icon.png`（母版）生成多尺寸 `assets/favicon.ico`，是更换应用图标的唯一入口；依赖 Pillow，故 Pillow 位于 `[dependency-groups].dev` 而非运行期依赖

### 角色批量导入

角色列表页的 **Import JSON** 按钮支持从 JSON 文件批量创建角色：文件由对话框选取（代码中不硬编码任何路径），格式支持根数组或 `{"characters": [...]}`，两种都由 `utils/filesystem.py` 的 `parse_character_list()` 解析。仓库内不再附带示例清单文件。

### 配置文件 `config/mod_manager_config.json`

保存用户本地状态：各游戏的主文件夹路径、仓库目录、当前游戏、游戏开关、隐藏角色，以及每个角色的浏览状态（当前启用的 MOD、是否网格视图）。

- 路径由 `paths.config_path()` 决定：开发模式为项目根目录下的 `config/` 子目录，打包后为 exe 同级的 `config/`；目录名与文件名分别由 `config/constants.py` 的 `CONFIG_DIR`、`CONFIG_FILE` 定义
- 该文件由应用**运行时自动创建**：`config_path()` 在返回路径前执行 `os.makedirs(config_dir(), exist_ok=True)`，因此首次运行、或用户删除了 `config/` 目录之后都会自动补建，无需手工创建
- `ConfigService._config_path()` 直接复用 `config_path()`，不再自行拼接路径（原先两处逻辑重复）
- 已写入 `.gitignore`（该规则不带斜杠，可匹配任意层级，对 `config/` 下的同名文件依然生效），属用户本地状态，不属于打包内容，不应提交

### UI 原型 `web/`（尚未接入应用）

`web/` 是一套 **pywebview + Vue 3 + Tailwind v4 + Vite 6** 的界面原型，用来验证「把展示层换掉、保留全部 Python 业务逻辑」的可行性。**它不参与现有 PySide6 应用的运行与打包**，`src/` 里的代码也不依赖它。

- 选型理由与三套视觉方案的对比记录见 `docs/version.md` 的 v2.7.0；v2.7.1 起已收敛为单一「极简工具风」
- `web/src/style.css` 的 `:root` 是**唯一**的观感参数来源（颜色、圆角、阴影、边框），组件只用 `.panel` / `.chip` / `.mod-card` / `.char-item` 等钩子类，不写死颜色
- 角色头像不在 `web/` 里维护：由 `tools/sync_web_icons.py` 从 `resources/icons/{ZMD,MC,ZZZ}` 复制到 `web/public/icons`，该目录已被 `.gitignore` 忽略
- **MOD 预览图同理**：`tools/sync_web_previews.py` 从本机 XXMI 的 `WWMI\Mods\ModList` 按角色抽 `preview.png`，缩到 420px 宽后写入 `web/public/previews/mc`（同样被忽略），并生成静态清单 `web/src/data/previews.generated.js`（**入库**，勿手改）。清单还带上真实文件夹名与启用状态，所以卡片展示的是本机真实 MOD
- 终末地本机没有 MOD 目录（无 EFMI），该游戏只有占位瓦片；卡片在图片 `@error` 时也会退化为占位瓦片，因此新克隆的仓库没有 `previews/` 也不会出现破图标
- 构建、预览与调试：

```sh
cd web && npm install && npm run build   # 产物在 web/dist

# 真实数据（本机 pywebview 窗口，依赖 WebView2）
uv run python tools\preview_web.py
# 临时指向别的 MOD 库，不写回用户配置
uv run python tools\preview_web.py --root "鸣朝=E:\XXMI Launcher\WWMI\Mods\ModList"
# 只起 HTTP 服务不开窗口（无头截图 / 排查用），随后访问打印出的 ?http=1 地址
uv run python tools\preview_web.py --serve-only 8765
```

- **产物是 ES module，必须经 HTTP 提供**：`file://` 下会被 CORS 拒绝加载，表现为白屏。因此 `preview_web.py` 自建 `ThreadingHTTPServer` 托管 `web/dist`，Vite 也必须 `base: './'`
- **live / demo 双模式**（`web/src/backend.js`）：有 `window.pywebview.api` 走真实数据；没有但 URL 带 `?http` 时走 REST 兜底 `/api/<method>`；都没有才回退 `web/src/data.js` 的演示数据。`App.vue` 会先等 `pywebviewready`（最多 1200ms），否则会误判成浏览器模式
- **本机图片服务**：`/fs?p=<urlquote 绝对路径>` 只放行各游戏目录与 `resources/`（`os.path.commonpath` 判定），越界返回 403。MOD 预览图、角色头像都走这条路径，不再复制进 `web/public`
- **导入预览图链路**（v2.7.3 起，必须保留）：`ModCard.vue` hover 出现的「更换预览图」按钮或整卡右键 → `PreviewImportDialog.vue` → 选文件 / 拖拽 / `Ctrl+V` 三种来源 → `Api.import_preview()` 解码 data URL 写成该 MOD 目录下的 `preview.png`
- 角色没有头像文件时 `Sidebar.vue` 退回首字头像 `.char-fallback`（真实库里 40+ 角色无图标），不要只留一个空框
- `tools/shoot_web.ps1` 用本地 HTTP 服务 + Edge 无头模式截图，支持 `-Queries 'layout=list;game=mc&character=Changli'`；每次使用全新临时 profile，否则会命中 HTTP 缓存截出旧画面
- `App.vue` 支持 `?peek=import` 直接把导入弹窗摊开，供无头截图与自查
- MOD 卡片是 `web/src/components/ModCard.vue`：预览图 4:5 `cover` + `object-position: 50% 18%`（真实 preview 的 h/w 实测 0.44~3.35，偏上裁切才留得住头部）、名称两行截断、状态点 + 开关。**禁用态只做 `saturate(.72)`，不要整片 `grayscale + opacity`**，否则整屏发灰、什么也看不清
- `pywebview` 目前登记在 `[dependency-groups].dev`，若最终采用需移入运行期依赖

### 文档归类

- `README.md`、`CLAUDE.md` 留在项目根目录
- 其余所有文档统一存放于 `docs/`：`framework.md`（架构分析）、`version.md`（版本改动记录）
