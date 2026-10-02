# MOD Manager

基于 **PySide6 + PySide6-Fluent-Widgets (qfluentwidgets)** 的桌面工具，用于管理游戏角色的模组（MOD）文件夹：角色分组、MOD 启用/禁用、压缩包拖拽安装、头像与预览图管理、多游戏切换。

## 功能

- **多游戏切换** — 终末地 / 鸣朝 / 绝区零 / 崩坏:星穹铁道 / 原神，各自独立的 MOD 目录，可在设置页启用或关闭
- **角色管理** — 扫描主文件夹下的子目录作为角色，支持新建、删除、从 JSON 批量导入、逐个导入头像、控制是否在主页展示
- **MOD 管理** — 轮播视图 + 网格视图双模式；启用某个 MOD 时自动禁用同角色下其余 MOD（通过给文件夹加 / 去 `"DISABLED "` 前缀实现，不移动文件内容）
- **拖拽安装** — 直接把 `.zip / .7z / .rar` 拖到 MOD 界面，后台线程解压并智能识别「单个顶层文件夹」布局
- **快捷键面板** — 解析 MOD 的 `.ini`（`[KeySwapN]` / `[Key...]` 节），人性化展示并支持点击编辑写回
- **仓库页面** — 集中存放待安装的压缩包，支持移动 / 解压 / 删除

## 环境要求

- Python 3.13（由 `.python-version` 指定）
- 依赖声明统一在 `pyproject.toml`：运行期 PySide6、PySide6-Fluent-Widgets、py7zr；开发期 pytest、pyinstaller

项目使用 **[uv](https://docs.astral.sh/uv/)** 管理 Python 版本、虚拟环境与依赖，精确版本锁定在 `uv.lock`。**无需 conda，也无需手动激活环境**——`uv run` 会自动使用项目根目录下的 `.venv/`。

## 安装依赖

```sh
# 创建 .venv 并按 uv.lock 精确安装（含 dev 依赖）
uv sync
```

首次执行会自动准备 Python 3.13 并写入 `.venv/`。

## 从源码运行

```sh
uv run python run.py
```

包已以可编辑模式装入 `.venv`，因此也可以直接调用入口脚本：

```sh
uv run mod-manager
```

## 运行测试

```sh
# 全部测试
uv run pytest tests/ -v

# 单个测试文件
uv run pytest tests/test_utils.py -v
```

> 测试模块内部通过 `sys.path.insert(0, "src")` 定位源码包，`pyproject.toml` 暂未配置 `[tool.pytest.ini_options]`。

## 打包

```sh
uv run pyinstaller "MOD Manager.spec" --noconfirm
```

产物位于 `dist/MOD Manager/`。`MOD Manager.spec` 会把 `assets/`、`resources/` 一并打包，并以 `assets/favicon.ico` 作为可执行文件图标。用户配置与运行时目录不属于打包内容。

## 更换应用图标

1. 把新图保存为 `assets/icon.png`（建议正方形，1024×1024 或更大；带透明通道会被保留）
2. 重新生成多尺寸图标：

```sh
uv run python tools/make_icon.py
```

生成的 `assets/favicon.ico` 含 16 / 24 / 32 / 48 / 64 / 128 / 256 共 7 档尺寸。`ui/main_window.py` 的 `setWindowIcon()` 与 `MOD Manager.spec` 的 `icon=` 都指向这个文件，因此**开发运行的窗口图标与打包产物的 exe 图标会同时更新**，无需改动任何代码。

## 依赖管理

```sh
uv add <包名>                   # 添加运行期依赖
uv add --dev <包名>             # 添加开发依赖
uv lock --upgrade && uv sync    # 升级到允许范围内的最新版本

# 需要传统 requirements.txt 时导出
uv export --format requirements-txt > requirements.txt
```

## 目录结构

```
.
├── run.py                          # 开发启动入口（临时把 src 加入 sys.path）
├── README.md                       # 本文件：项目简介与上手指南
├── CLAUDE.md                       # 协作 / AI 助手指南
├── pyproject.toml                  # 项目元数据与依赖声明（唯一来源）
├── uv.lock                         # uv 锁定的精确依赖版本（需入库）
├── .python-version                 # uv 使用的 Python 版本（3.13）
├── MOD Manager.spec                # PyInstaller 打包配置
├── assets/                         # 应用图标：favicon.ico（窗口/打包）+ icon.png（母版）
├── config/                         # 运行时自动生成：用户配置（已 gitignore）
├── docs/                           # 项目文档
│   ├── framework.md                # 架构分析：目录结构、分层、数据流、信号总览
│   └── version.md                  # 逐版本改动记录
├── resources/icons/                # 角色头像，按游戏分子目录（ZMD/MC/ZZZ/SR/YS）
├── src/mod_manager/                # 主包（src-layout）
│   ├── main.py                     # QApplication 启动入口
│   ├── __main__.py                 # python -m mod_manager 入口
│   ├── config/                     # 常量定义 + 配置持久化
│   ├── models/                     # 不可变 dataclass 数据对象
│   ├── services/                   # 业务逻辑（无状态）
│   ├── ui/                         # FluentWindow + 页面 + 自定义组件
│   └── utils/                      # 纯文件系统 / 路径 / INI / 解压工具
├── tests/                          # pytest 单元测试
└── tools/                          # 离线辅助脚本
    ├── fix_texcoord_stride.py      # 绝区零贴图坐标缓冲修复工具
    └── make_icon.py                # 由 assets/icon.png 生成多尺寸 favicon.ico
```

> `config/mod_manager_config.json` 是本地用户配置（记录各游戏目录、仓库目录、隐藏角色、角色浏览状态等），由程序在首次运行时自动创建（`config/` 目录不存在时会一并创建）。它已被 `.gitignore` 忽略，不应提交。

## 架构

分层架构、完整数据流与信号连接总览见 **[docs/framework.md](docs/framework.md)**。

| 层 | 职责 |
|---|---|
| `ui/` | 所有 Qt 组件；`ui/main_window.py` 是唯一控制器，持有全部状态并串联信号 |
| `services/` | `CharacterService` / `ModService`，无状态业务逻辑 |
| `models/` | `@dataclass(frozen=True)` 不可变数据对象 |
| `config/` + `utils/` | 常量、配置持久化、纯文件系统与解析工具（`utils/` 无 Qt 依赖） |

## 相关文档

- [docs/framework.md](docs/framework.md) — 中文架构分析（四层架构、数据流、设计特点与可改进点）
- [docs/version.md](docs/version.md) — 逐版本改动记录（具体文件、改动内容、效果与原因）
- [CLAUDE.md](CLAUDE.md) — 开发环境、常用命令与协作约定
