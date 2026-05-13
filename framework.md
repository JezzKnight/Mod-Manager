# Mod Manager 项目架构分析

## 项目概述

Mod Manager 是一个基于 **PySide6** 的桌面应用，用于管理游戏角色的模组（Mod）文件夹。核心功能包括：管理角色文件夹、导入/禁用模组、管理角色头像。

## 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.10+ | 运行时 |
| PySide6 | Qt 桌面 UI 框架 |
| Pillow (Pillow>=10.0.0) | 图片处理（通过 QPixmap 间接使用） |
| setuptools | 打包构建 |
| pytest | 单元测试 |

## 目录结构

```
.
├── run.py                          # 开发启动入口（临时添加 src 到 sys.path）
├── pyproject.toml                  # 项目元数据与依赖声明
├── requirements.txt                # pip 依赖清单
├── chara_list.json                 # 角色名称清单（用于批量导入）
├── mod_manager_config.json         # 用户本地配置（gitignore）
├── assets/                         # 应用静态资源（favicon.ico 等）
├── resources/icons/                # 角色头像存储目录
├── src/mod_manager/                # 主包（遵循 src-layout）
│   ├── __init__.py
│   ├── __main__.py                 # `python -m mod_manager` 入口
│   ├── main.py                     # QApplication 启动入口
│   ├── config/
│   │   ├── constants.py            # 全局常量
│   │   └── settings.py             # ConfigService — 本地 JSON 配置读写
│   ├── models/
│   │   ├── character.py            # Character 数据类
│   │   └── mod_entry.py            # ModEntry / ImportResult 数据类
│   ├── services/
│   │   ├── character_service.py    # 角色业务逻辑
│   │   └── mod_service.py          # 模组业务逻辑
│   ├── ui/
│   │   ├── main_window.py          # 主窗口控制器（核心）
│   │   ├── styles.py               # QSS 样式常量
│   │   ├── pages/
│   │   │   ├── home_page.py        # 主页构建器
│   │   │   └── editor_page.py      # 编辑器页构建器
│   │   └── widgets/
│   │       └── mod_card.py         # 模组卡片组件
│   └── utils/
│       ├── filesystem.py           # 文件系统工具函数
│       └── paths.py                # 路径解析工具函数
└── tests/
    ├── test_models.py              # 模型单元测试
    ├── test_services.py            # 服务层单元测试
    └── test_utils.py               # 工具函数单元测试
```

## 分层架构

项目采用清晰的 **四层架构**：

```
┌─────────────────────────────────────────┐
│  UI 层 (ui/)                             │
│  Qt Widgets, QSS 样式, 信号/槽绑定        │
│  Pages 是构建器，不是 QWidget 子类         │
├─────────────────────────────────────────┤
│  服务层 (services/)                      │
│  CharacterService, ModService           │
│  无状态设计，纯业务逻辑                     │
├─────────────────────────────────────────┤
│  模型层 (models/)                        │
│  @dataclass(frozen=True) 不可变数据对象    │
│  Character, ModEntry, ImportResult       │
├─────────────────────────────────────────┤
│  配置/工具层 (config/ + utils/)           │
│  常量定义、配置持久化、文件系统操作          │
└─────────────────────────────────────────┘
```

### 各层职责

#### 1. 模型层 (`models/`)

所有模型使用 `@dataclass(frozen=True)` 定义为**不可变对象**：

- **`Character`** — 角色实体：`name`、`path`（文件夹路径）、`icon_path`（头像路径）
- **`ModEntry`** — 模组实体：`folder_name`、`path`、`display_name`、`disabled`、`preview_path`（可选）
- **`ImportResult`** — 导入操作结果：`total`、`created`、`errors`（错误元组）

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

##### 核心控制器：`ModManagerWindow`

`main_window.py` 是整个应用的**唯一控制器**，负责：

- 持有所有状态：`main_folder`、`characters`、`selected_character_name`
- 实例化并持有所有服务（`ConfigService`、`CharacterService`、`ModService`）
- 连接所有 UI 信号的槽函数
- 协调页面间导航与数据刷新

**页面切换使用 `QStackedWidget`**：`home_page`（索引 0）和 `editor_page`（索引 1）。

##### 页面构建器模式

`HomePage` 和 `EditorPage` **不是 QWidget 子类**，而是**构建器（Builder）类**：

```python
class HomePage:
    def build(self) -> QWidget:
        # 创建界面，将子控件暴露为实例属性
        ...
        self.choose_folder_button = QPushButton(...)
        self.mod_grid = QGridLayout(...)
        return page
```

这种模式的好处：
- 分离界面构建与业务逻辑
- 构建器实例是访问子控件的"句柄"
- 便于在控制器中按需操作特定控件

##### 样式管理

`styles.py` 集中管理所有 QSS 样式：
- 按功能划分：`HOME_TOOLBAR_STYLE`、`FOLDER_BUTTON_STYLE`、`DELETE_BUTTON_STYLE`
- 通过函数生成动态样式：`char_button_style(selected)`、`mod_card_style(disabled)`
- 使用语义化颜色变量（`CARD_DISABLED_BG` 等）

##### 自定义组件：`ModCard`

`ModCard(QFrame)` 是唯一的自定义 QWidget：
- 显示模组预览图（`THUMB_SIZE = 280x210`）
- 显示模组名称和启用/禁用状态
- 左键点击触发 `toggled` 信号，传递 `ModEntry` 对象

#### 4. 配置/工具层 (`config/` + `utils/`)

##### `config/constants.py`
定义全局常量：应用标题、文件过滤规则、预览图候选名、缩略图尺寸等。

##### `config/settings.py`
`ConfigService` 负责本地配置持久化：
- JSON 文件读写（`mod_manager_config.json`）
- 当前仅存储 `main_folder` 一个字段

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

## 数据流

```
用户操作
  │
  ▼
QMainWindow (控制器)
  │  持有 main_folder 状态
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
  ├── rebuild_character_bar()  — 重建角色按钮栏
  ├── rebuild_mod_grid()       — 重建模组卡片网格
  └── refresh_character_table() — 刷新编辑器表格
```

### 关键业务流程

1. **选择主文件夹** → 保存到 `ConfigService` → `scan_characters()` 扫描子文件夹
2. **选择角色** → 更新 `selected_character_name` → `rebuild_mod_grid()` 显示该角色的模组
3. **点击模组卡片** → `ModCard.toggled` 信号 → `toggle_mod()` → `ModService.toggle_mod()` 重命名文件夹 → 重建网格
4. **导入模组** → 文件对话框选择压缩包 → `ModService.import_mod_archives()` 复制文件

## 设计特点

### 优点

- **分层清晰**：模型-服务-UI 职责分明，修改一层不影响其他层
- **单一控制器**：`ModManagerWindow` 是唯一的协调点，避免信号混乱
- **不可变模型**：`frozen=True` 防止意外修改，数据流可追溯
- **构建器模式**：页面构建与逻辑分离，便于测试和维护
- **安全封装**：文件系统操作均有 OSError 保护

### 可改进点

- `ModManagerWindow` 职责过重（约 380 行），包含状态管理、信号连接、UI 更新、业务逻辑调用等所有职责
- 页面构建器属性裸露（`home_builder.path_label`），控制器与 UI 细节耦合
- 测试未配置 `pytest` 集成（`pyproject.toml` 中无 `[tool.pytest]`），需手动 `sys.path.insert`
- 服务层 `CharacterService.import_avatar()` 依赖 `QPixmap`（Qt 类型），破坏了服务层的纯净性

## 扩展指南

- **新增页面**：创建新的 Page Builder 类 → 在 `QStackedWidget` 中添加 → 在 `ModManagerWindow` 中添加导航方法
- **新增模型**：在 `models/` 下添加 `@dataclass(frozen=True)` 类
- **新增服务**：在 `services/` 下添加无状态 Service 类
- **新增工具函数**：在 `utils/` 对应模块中添加纯函数
