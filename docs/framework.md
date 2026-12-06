# Mod Manager 项目架构分析

## 项目概述

Mod Manager 是一个基于 **PySide6 + PySide6-Fluent-Widgets (qfluentwidgets)** 的桌面应用，用于管理游戏角色的模组（Mod）文件夹。核心功能包括：管理角色文件夹、导入/禁用模组、管理角色头像、多游戏切换。

## 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.13 | 运行时（由 `.python-version` 指定） |
| PySide6 6.11 | Qt 桌面 UI 框架 |
| PySide6-Fluent-Widgets 1.11 | Fluent Design 组件库（侧边栏、设置卡片、通知等） |
| py7zr | `.7z` 压缩包解压 |
| uv | Python 版本、虚拟环境与依赖管理（`uv.lock` 锁定精确版本） |
| setuptools | 构建后端（`setuptools.build_meta`） |
| pytest | 单元测试 |

> 图片处理全部经由 Qt（`QPixmap` / `QIcon`），因此**不依赖 Pillow**。该依赖曾列在 `pyproject.toml` 与 `requirements.txt` 中，但代码从未 import 过，已移除。

## 开发环境

使用 **uv** 管理环境，不需要 conda，也不需要手动激活：

```sh
uv sync                    # 创建 .venv 并按 uv.lock 安装依赖
uv run python run.py       # uv run 会自动使用项目根目录下的 .venv/
```

## 目录结构

```
.
├── run.py                          # 开发启动入口（临时添加 src 到 sys.path）
├── README.md                       # 仓库首页：项目简介与上手指南
├── CLAUDE.md                       # 协作 / AI 助手指南
├── pyproject.toml                  # 项目元数据与依赖声明（唯一来源）
├── uv.lock                         # uv 锁定的精确依赖版本（需入库）
├── .python-version                 # uv 使用的 Python 版本（3.13）
├── MOD Manager.spec                # PyInstaller 打包配置
├── assets/                         # 应用图标：favicon.ico（窗口/打包）+ icon.png（母版）
├── config/                         # 运行时自动生成 — 用户配置（gitignore）
├── docs/                           # 项目文档
│   ├── framework.md                # 本文 — 架构分析
│   └── version.md                  # 版本改动记录
├── resources/icons/                # 角色头像存储目录
│   ├── ZMD/                       # 终末地角色图标
│   ├── MC/                        # 鸣朝角色图标
│   └── ZZZ/                       # 绝区零角色图标
├── tools/                          # 离线辅助脚本
│   ├── fix_texcoord_stride.py      # 绝区零贴图坐标缓冲修复工具
│   └── make_icon.py                # 由 assets/icon.png 生成多尺寸 favicon.ico
├── src/mod_manager/                # 主包（遵循 src-layout）
│   ├── __init__.py
│   ├── __main__.py                 # `python -m mod_manager` 入口
│   ├── main.py                     # QApplication 启动入口（默认浅色主题）
│   ├── config/
│   │   ├── constants.py            # 全局常量（游戏列表、图标目录映射、过滤规则等）
│   │   └── settings.py             # ConfigService — 多游戏/仓库/隐藏角色配置 JSON 读写
│   ├── models/
│   │   ├── character.py            # Character 数据类
│   │   └── mod_entry.py            # ModEntry / ImportResult / ShortcutEntry
│   ├── services/
│   │   ├── character_service.py    # 角色业务逻辑（支持游戏名参数）
│   │   ├── mod_service.py          # 模组业务逻辑（含 enable_single_mod）
│   │   └── refresh_service.py      # 切换 MOD 后触发 3DMigoto 重载（两级触发）
│   ├── ui/
│   │   ├── main_window.py          # 主窗口控制器（FluentWindow 子类，核心）
│   │   ├── workers.py              # PreviewLoader / ExtractWorker / ModImportWorker 后台线程
│   │   ├── pages/
│   │   │   ├── home_page.py        # 主页 MOD 展示（QWidget 子类）
│   │   │   ├── editor_page.py      # 角色编辑器（QWidget 子类，5 列表格）
│   │   │   ├── repo_page.py        # 仓库文件管理（QWidget 子类）
│   │   │   └── settings_page.py    # 设置页（QWidget 子类）
│   │   └── widgets/
│   │       ├── mod_viewer.py       # ModViewer — 轮播 + 网格双视图 MOD 展示
│   │       ├── game_selector.py    # GameSelector — 等宽胶囊式游戏切换条
│   │       └── mod_card.py         # ModCard — 遗留组件，当前无引用
│   └── utils/
│       ├── archives.py             # 压缩包解压引擎（zip / 7z / rar，无 Qt 依赖）
│       ├── filesystem.py           # 文件系统工具函数
│       ├── ini_parser.py           # INI 快捷键解析
│       ├── paths.py                # 路径解析（含图标子目录路由）
│       └── winapi.py               # Win32 封装：前台窗口 / 进程名 / SendInput（纯 ctypes）
└── tests/
    ├── test_models.py              # 模型单元测试
    ├── test_services.py            # 服务层单元测试
    ├── test_utils.py               # 工具函数单元测试
    ├── test_archives.py            # 解压引擎单元测试
    └── test_refresh.py             # 自动刷新服务单元测试
```

## 分层架构

项目采用清晰的 **四层架构**：

```
┌──────────────────────────────────────────────────┐
│  UI 层 (ui/)                                      │
│  FluentWindow + NavigationInterface 侧边栏导航      │
│  Fluent Design 组件，Signal/Slot 绑定              │
│  Pages 是 QWidget 子类，非构建器模式                 │
├──────────────────────────────────────────────────┤
│  服务层 (services/)                                │
│  CharacterService, ModService                     │
│  无状态设计，纯业务逻辑                               │
├──────────────────────────────────────────────────┤
│  模型层 (models/)                                  │
│  @dataclass(frozen=True) 不可变数据对象              │
│  Character, ModEntry, ImportResult, ShortcutEntry │
├──────────────────────────────────────────────────┤
│  配置/工具层 (config/ + utils/)                     │
│  常量定义、配置持久化、文件系统操作、INI 解析          │
└──────────────────────────────────────────────────┘
```

### 各层职责

#### 1. 模型层 (`models/`)

所有模型使用 `@dataclass(frozen=True)` 定义为**不可变对象**：

- **`Character`** — 角色实体：`name`、`path`（文件夹路径）、`icon_path`（头像路径）
- **`ModEntry`** — 模组实体：`folder_name`、`path`、`display_name`、`disabled`、`preview_path`（可选）
- **`ImportResult`** — 导入操作结果：`total`、`created`、`errors`（错误元组）
- **`ShortcutEntry`** — 快捷键条目：`label`（如 "Swap 1"）、`key`（如 "Ctrl+↑"）

不可变设计的好处：数据流转安全，不会意外修改；状态变更时需创建新实例，行为可预测。

#### 2. 服务层 (`services/`)

所有服务方法为**静态方法或纯实例方法**，无内部状态：

- **`CharacterService`** — 角色 CRUD：
  - `list_characters()` — 扫描主文件夹下的子文件夹作为角色列表
  - `create_character()` — 创建新角色文件夹（校验非法字符）
  - `delete_character()` — 删除角色文件夹（`shutil.rmtree`）
  - `import_characters_from_json()` — 从 JSON 批量导入角色
  - `import_avatar()` — 导入角色头像（用 QPixmap 读取并保存为 PNG）

- **`ModService`** — 模组管理：
  - `list_mods()` — 列出角色下的所有模组文件夹
  - `toggle_mod()` — 切换模组启用/禁用（通过重命名文件夹添加/移除 `"DISABLED "` 前缀）
  - `import_mod_archives()` — 导入模组压缩包
  - `unique_dest_path()` — 处理文件名冲突（自动追加序号）

#### 3. UI 层 (`ui/`)

##### 核心控制器：`ModManagerWindow(FluentWindow)`

`main_window.py` 是整个应用的**唯一控制器**，继承自 `FluentWindow`，负责：

- 持有所有状态：`active_game`、`characters`、`selected_character_name`
- 实例化并持有所有服务（`ConfigService`、`CharacterService`、`ModService`）
- 连接所有 UI 信号的槽函数
- 协调页面间导航与数据刷新

**页面导航使用 FluentWindow 内建的 `NavigationInterface` 侧边栏**：
- Home（`FluentIcon.HOME`）— 顶部
- Editor（`FluentIcon.EDIT`）— 顶部
- Settings（`FluentIcon.SETTING`）— 底部

切换页面时通过 `self.stackedWidget.currentChanged` 信号自动触发对应页面数据刷新。

##### 页面结构

所有页面均为 **QWidget 子类**，UI 在 `__init__` 中构建：

- **`HomePage`**：游戏选择器（`SegmentedWidget`）+ 工具栏（置顶开关）+ 角色栏（头像卡片 + 左右箭头滚动）+ `ModViewer`（轮播/网格双视图）+ 状态标签
- **`EditorPage`**：游戏选择器 + 工具栏按钮 + 5 列角色表格（Image / Name / Mods / Show / Edit File），Show 列 `SwitchButton` 控制主页可见性
- **`RepositoryPage`**：文件列表（主题感知）+ 工具栏（移动 / 解压 / 删除 / 刷新），移动弹出角色选择面板，解压在后台线程执行，支持 7z/rar/zip
- **`SettingsPage`**：`SettingCardGroup` × 3（游戏路径 / 仓库路径 / 外观）+ 主题切换开关

##### 样式管理

- 不再使用手写 QSS（整个 `styles.py` 已删除）
- 主题通过 `setTheme(Theme.DARK)` 在 `main.py` 中全局应用
- Fluent 组件自带暗色主题样式，按钮/卡片/设置页均自动适配
- 角色栏选中态仅保留一条内联 `border: 2px solid #0078d4` 样式

##### 自定义组件：`ModViewer`

`ModViewer` 继承自 `QWidget`，是 MOD 展示的核心组件：

- **轮播视图**：顶部标题栏（田字切换按钮 + MOD 名称 + 右键按钮）+ 中部预览区（左右箭头 + `ElevatedCardWidget` 预览大图 + 240px 快捷键面板）+ 底部略缩图条（`_Thumbnail` 60×60，滚轮横向滚动）
- **网格视图**：`FlowLayout` 排列 `_GridCard`（180×220），点击卡片启用 MOD 并切回轮播
- 无预览时显示 `_DropPreviewArea`（虚线拖拽上传区，拖入图片自动保存为 `preview.png`）
- 快捷键面板由 `ini_parser.parse_shortcuts()` 填充，主题感知

##### 后台线程

- **`ExtractWorker(QThread)`**：多文件解压，支持 7z（py7zr）/ rar（WinRAR 自动搜索）/ zip（内置），同名文件夹冲突检测

##### 通知与对话框

- **`InfoBar`**：非模态通知（success/warning/error/info），自动消失
- **`Dialog`**：模态确认框（删除确认等）
- **`MessageBoxBase`**：自定义表单对话框（新建角色、重命名）

#### 4. 配置/工具层 (`config/` + `utils/`)

##### `config/constants.py`
定义全局常量：应用标题、三款游戏名称、文件过滤规则、预览图候选名列表、缩略图尺寸等。

##### `config/settings.py`
`ConfigService` 负责本地配置持久化：
- JSON 文件读写（`mod_manager_config.json`）
- 配置格式：`{"games": {"终末地": "path", ...}, "active_game": "终末地"}`
- 支持多游戏独立路径管理

##### `utils/paths.py`
路径解析工具，核心函数 `base_dir()` 处理两种运行模式：
- **开发模式**：通过 `__file__` 向上四级目录到项目根
- **打包模式**（PyInstaller）：使用 `sys.executable` 所在目录

##### `utils/filesystem.py`
文件系统操作工具：
- `safe_listdir()` / `is_dir()` — 安全封装（捕获 OSError）
- `is_mod_disabled()` / `display_mod_name()` / `toggle_mod_name()` — "DISABLED " 前缀处理
- `find_preview_image()` — 在模组文件夹中查找预览图（按预设名称匹配 → 回退到任意图片文件）
- `parse_character_list()` — 解析角色 JSON（支持根数组或 `{"characters": [...]}` 两种格式）

##### `utils/ini_parser.py`
Mod INI 配置文件解析：
- `find_ini_files()` — 递归查找 `.ini` 文件
- `parse_shortcuts()` — 解析 `[KeySwapN]` 节，提取快捷键映射
- `_humanize_key()` — 将 `ctrl shift vk_up` 转换为 `Ctrl+Shift+↑`

## 数据流

```
用户操作
  │
  ▼
FluentWindow (控制器)
  │  持有 active_game 状态
  │  调用 Service 执行业务逻辑
  ▼
Service (业务层)
  │  操作文件系统
  │  返回 Model 实例
  ▼
Model (不可变数据)
  │  回传给控制器
  ▼
控制器更新 UI
  ├── rebuild_character_bar()     — 重建角色按钮栏
  ├── rebuild_mod_grid()          — 重建模组卡片流式布局
  ├── refresh_character_table()   — 刷新编辑器表格
  └── _refresh_settings_paths()   — 刷新设置页路径
```

### 关键业务流程

1. **切换游戏** → `SegmentedWidget` 点击 → `game_selected` 信号 → `_switch_game()` 更新 `active_game` → `scan_characters()` 过滤隐藏角色 → 重建角色栏和 MOD 展示
2. **选择角色** → 角色头像卡片点击 → `select_character()` 更新 `selected_character_name` → `rebuild_mod_grid()` 加载该角色的 MOD 列表到 `ModViewer`
3. **切换 MOD** → 略缩图点击 / 左右箭头 → `mod_enabled` 信号 → `_enable_mod()` → `ModService.enable_single_mod()` 启用一个并禁用其余
4. **网格模式** → 田字按钮 → `_show_mod_grid()` 禁用全部 MOD → 网格展示所有 MOD → 点击卡片启用并返回轮播
5. **仓库操作** → 解压（ExtractWorker 线程）、移动（_CharPicker 弹窗）、删除（shutil/os）
6. **页面切换** → 侧边栏点击 → `stackedWidget.currentChanged` → `_on_page_changed()` 自动刷新对应页面数据

## 信号连接总览

```
HomePage.game_selected          → _switch_game
HomePage.pin_switch.checkedChanged → _toggle_pin
HomePage.mod_viewer.mod_enabled → _enable_mod
HomePage.mod_viewer.grid_toggle_requested → _show_mod_grid
HomePage.mod_viewer.grid_mod_clicked → _enable_from_grid
HomePage.mod_viewer.preview_dropped → _on_preview_dropped
HomePage.mod_viewer.add_mod_clicked → add_mod_files
HomePage.mod_viewer.refresh_clicked → refresh_all
EditorPage.game_selected        → _switch_editor_game
EditorPage.new_character_button → new_character
EditorPage.import_json_button   → import_characters_json
RepositoryPage.extract_requested → _extract_repo_file (ExtractWorker)
SettingsPage.folder_choose_requested → _choose_game_folder
SettingsPage.repo_folder_requested → _choose_repo_folder
stackedWidget.currentChanged    → _on_page_changed (自动刷新)
角色卡片 mousePressEvent        → select_character
```

## 设计特点

### 优点

- **分层清晰**：模型-服务-UI 职责分明，修改一层不影响其他层
- **单一控制器**：`ModManagerWindow` 是唯一的协调点，避免信号混乱
- **不可变模型**：`frozen=True` 防止意外修改，数据流可追溯
- **Fluent Design**：专业的 Windows 11 风格 UI，暗色主题，统一视觉
- **非阻塞反馈**：`InfoBar` 通知不中断用户操作流
- **异步加载**：`PreviewLoader` 后台线程加载预览图，UI 瞬间响应
- **安全封装**：文件系统操作均有 OSError 保护

### 可改进点

- `ModManagerWindow` 职责较重，包含状态管理、信号连接、UI 更新、业务逻辑调用等所有职责
- 服务层 `CharacterService.import_avatar()` 依赖 `QPixmap`（Qt 类型），破坏了服务层的纯净性
- 测试未配置 `pytest` 集成（`pyproject.toml` 中无 `[tool.pytest]`），需手动 `sys.path.insert`

## 扩展指南

- **新增页面**：创建 `QWidget` 子类 → 在 `_setup_pages()` 中实例化 → 在 `_setup_navigation()` 中 `addSubInterface()` 注册
- **新增模型**：在 `models/` 下添加 `@dataclass(frozen=True)` 类
- **新增服务**：在 `services/` 下添加无状态 Service 类
- **新增工具函数**：在 `utils/` 对应模块中添加纯函数
- **新增游戏**：在 `constants.py` 的 `GAME_NAMES` 中添加游戏名，HomePage 和 SettingsPage 会自动适配
