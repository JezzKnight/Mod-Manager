# Mod Manager 版本改动记录

## v1.0.0 — 项目架构文档化

**日期**: 2026-05-13

**新增文件**:
- `CLAUDE.md` — Claude Code 协作指南，涵盖常用命令、分层架构、数据流、关键文件说明
- `framework.md` — 中文项目架构分析，包含目录结构、四层架构图、数据流、设计特点及可改进点
- `.gitignore` — IDE/OS/Python 忽略规则


---

## v1.1.0 — 角色卡片与 Mod 卡片 UI 重构

**日期**: 2026-05-13

### `src/mod_manager/config/constants.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 30 | `CHAR_AVATAR_SIZE = QSize(103, 103)` | 角色头像展示尺寸从 150×120 改为 103×103 正方形 |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 161-173 | 角色按钮 `setToolButtonStyle` 逻辑重写 | 有头像时使用 `ToolButtonIconOnly`（仅图标），无头像时使用 `ToolButtonTextOnly`（居中文字显示角色名） |
| 163 | 按钮尺寸 `180×138` → `122×122` | 宽度与头像尺寸保持 9px 间距（与上方工具栏到下方边框的距离一致） |
| 176 | `char_button_style` 新增 `text_only` 参数 | 传入 `pix.isNull()` 区分图标/文字模式 |

### `src/mod_manager/ui/widgets/mod_card.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 18-25 | 移除 `setFixedSize(THUMB_SIZE)` | 预览图不再固定 280×210，改用 `setMinimumHeight(200)` + stretch factor(1) 自适应填充 |
| 23 | 卡片高度 `330` → `350` | 为预览图提供更多纵向空间 |
| 24 | 内边距 `10,10,10,10` → `10,10,10,6` | 底部留白收紧 |
| 25 | 间距 `8` → `4` | 元素间距缩小 |
| 33 | 名称标签高度 `50` → `28` | 名称占比缩小 |
| 41 | 状态标签新增 `setFixedHeight(20)` | 状态栏固定高度 |
| 35 | 新增 `bottom_row` (QHBoxLayout) | 状态标签与齿轮按钮同行，stretch 分隔 |

### `src/mod_manager/ui/styles.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 53-60 | `char_button_style(selected, text_only)` | 新增 `text_only` 参数：文字模式时追加 `font-size: 12pt; font-weight: bold;` 使角色名居中醒目 |


---

## v1.2.0 — Mod 快捷键解析与展示

**日期**: 2026-05-13

### 新增文件: `src/mod_manager/utils/ini_parser.py`

解析 Mod 文件夹中的 `.ini` 配置文件，提取 `[KeySwapN]` / `[KeySwap_N]` 节中定义的切换快捷键。

**核心函数**:
| 函数 | 功能 |
|---|---|
| `find_ini_files(mod_folder)` | 递归查找 `.ini` 文件 |
| `parse_shortcuts(mod_folder)` | 解析所有 `.ini` 文件的快捷键，返回 `ShortcutEntry` 列表 |
| `_parse_key_swaps(lines)` | 逐行解析 `[KeySwapN]` 节，提取 key / variable / condition |
| `_humanize_key(raw)` | 将 `ctrl no_shift no_alt 7` 人性化为 `Ctrl+7`，支持 VK_ 虚拟键码和方向词 |

**键盘符号映射**:
- 修饰键: `ctrl`→Ctrl, `shift`→Shift, `alt`→Alt
- 虚拟键: `VK_UP`→↑, `VK_DOWN`→↓, `VK_LEFT`→←, `VK_RIGHT`→→, `VK_NUMPAD0-9`→Num0-9 等
- 文字键: `up`→↑, `down`→↓, `left`→←, `right`→→
- 未绑定: `key = _` → 自动过滤

### `src/mod_manager/models/mod_entry.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 22-25 | 新增 `ShortcutEntry` 数据类 | `@dataclass(frozen=True)`, 字段: `label: str`, `key: str` |

### `src/mod_manager/models/__init__.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 2 | 导入 `ShortcutEntry` | 从 `mod_entry` 模块导出 |
| 4 | `__all__` 新增 `"ShortcutEntry"` | 包级公开接口 |

### `src/mod_manager/utils/__init__.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 10 | 新增 `from .ini_parser import find_ini_files, parse_shortcuts` | 工具函数导出 |
| 28-29 | `__all__` 新增 `"find_ini_files"`, `"parse_shortcuts"` | 包级公开接口 |

### `src/mod_manager/ui/widgets/mod_card.py` — 齿轮按钮与弹窗

| 改动 | 说明 |
|---|---|
| 新增 `ShortcutPopup(QFrame)` | `Qt.Tool \| Qt.FramelessWindowHint` 无边框悬浮窗，深色背景 (`#37474f`)，显示 `label: key` 格式的快捷键列表，定位在卡片右侧 6px 处 |
| 新增 `gear_button` (QPushButton "⚙") | 24×24 透明齿轮按钮，位于状态栏右侧，`hover` 时高亮金色 (`#ffd54f`) |
| 新增 `_toggle_shortcuts()` | 点击齿轮：解析 `.ini` → 创建 `ShortcutPopup` → 安装事件过滤器（点击外部自动关闭） |
| 新增 `_dismiss_popup()` | 关闭并销毁弹窗，移除事件过滤器 |
| 新增 `eventFilter()` | 监听 `WindowDeactivate` / `Close` 事件自动关闭弹窗 |
| `mousePressEvent` 增加齿轮判断 | 点击齿轮不触发射频切换，点击卡片其他区域先关闭弹窗再切换 |

### `src/mod_manager/ui/styles.py` — 新增样式

| 常量 | 说明 |
|---|---|
| `GEAR_BUTTON_STYLE` | 齿轮按钮透明背景、灰色图标、hover 金色高亮 |
| `SHORTCUT_POPUP_STYLE` | 弹窗深灰背景、灰蓝边框、6px 圆角 |


---

## v1.3.0 — 兼容性修复与弹窗生命周期

**日期**: 2026-05-13

### `src/mod_manager/utils/ini_parser.py`

| 行号 | 问题 | 修复 |
|---|---|---|
| 9 | `[KeySwap_0]`（下划线格式）不识别 | 正则 `^\[KeySwap(\d+)\]$` → `^\[KeySwap_?(\d+)\]$` |
| 22-59 | `VK_NUMPAD1` 等键名不识别 | `_KEY_MAP` 字典键从大写改为小写（如 `"vk_numpad1"`），与 `part.lower()` 统一匹配 |
| 54-56 | `down`/`up`/`left`/`right` 纯文字方向键未映射 | 新增 `"up"→↑`, `"down"→↓`, `"left"→←`, `"right"→→` |
| 81 | 单字符键被强制大写（如 `p`→`P`） | 改为 `part.upper() if len(part) > 1 else part`，单字符保留原样 |
| 164 | `$active0 == 1` 条件不匹配 | 字符串包含检查 `"$active == 1"` → 正则 `re.search(r"\$active\d*\s*==\s*1", condition)`，支持 `$active` / `$active0` / `$active1` 等变体 |

### `src/mod_manager/ui/main_window.py` — 弹窗生命周期

| 行号 | 改动 | 说明 |
|---|---|---|
| 197-198 | 新增 `hasattr(widget, '_dismiss_popup')` 检查 | `clear_mod_grid` 删除卡片前先关闭快捷键弹窗，解决切换角色后旧弹窗残留问题 |

### `src/mod_manager/ui/widgets/mod_card.py` — 销毁时清理

| 行号 | 改动 | 说明 |
|---|---|---|
| 79 | 新增 `self.destroyed.connect(self._dismiss_popup)` | ModCard 被销毁时自动关闭弹窗 |


---

## v1.3.1 — 快捷键弹窗跟随窗口 + 固定高度滚动

**日期**: 2026-05-13

### `src/mod_manager/ui/widgets/mod_card.py`

**ShortcutPopup 重构**:

| 改动 | 说明 |
|---|---|
| 移除 `parent` 构造参数 | 弹窗为独立 `Qt.Tool` 窗口，无需父控件 |
| 新增 `QScrollArea` | 快捷键列表置于滚动区域中，标题"快捷键"固定在顶部不滚动 |
| 移除 `self.adjustSize()` | 高度改为 `self.setFixedHeight(card_widget.height())`，与 ModCard 高度（350px）一致 |
| 滚动条样式 | 深色背景 `#263238`，6px 宽，圆角手柄 `#546e7a`，隐藏上下箭头 |
| `cl.addStretch()` | 列表末尾弹性空间，条目少时不撑满 |

**窗口移动跟踪**:

| 行号 | 改动 | 说明 |
|---|---|---|
| 93 | 新增 `self._tracked_window` | 缓存顶窗口引用 |
| 156-159 | `_toggle_shortcuts` 新增 `window.installEventFilter(self)` | 弹窗显示时在顶层窗口安装事件过滤器 |
| 170-172 | `_dismiss_popup` 新增 `removeEventFilter` | 弹窗关闭时移除窗口事件过滤器 |
| 183-185 | `eventFilter` 新增 `QEvent.Move` 处理 | 主窗口拖动时调用 `popup.position_near_card()` 重新定位弹窗 |
| 181 | `QEvent.Close` 处理新增 `_tracked_window = None` | 弹窗关闭时清空窗口引用 |


---

## v1.4.0 — FlowLayout 替代 QGridLayout + 内联快捷键面板

**日期**: 2026-05-13

### 新增文件: `src/mod_manager/ui/widgets/flow_layout.py`

自定义 `FlowLayout(QLayout)` — 流式布局，子项按行排列，宽度超出自动换行：
- `heightForWidth(width)` 支持，配合 `QScrollArea.setWidgetResizable(True)` 正确计算高度
- 独立控制水平/垂直间距（`h_spacing` / `v_spacing`）
- 子项宽度动态变化时通过 `updateGeometry()` 触发重排

### `src/mod_manager/ui/widgets/mod_card.py` — 从浮窗重构为内联面板

**架构变更**:
- **移除** `ShortcutPopup(QFrame)` 浮窗类、`_tracked_window`、`eventFilter`、窗口跟踪逻辑、`destroyed` 信号连接
- ModCard 外层布局从 `QVBoxLayout` 改为 `QHBoxLayout`：`[body (320px) | shortcut_panel (200px)]`
- `setFixedSize(320, 350)` → `setFixedHeight(350)` + `setMinimumWidth(320)`

**新增内联面板 `_build_shortcut_panel()`**:
| 元素 | 说明 |
|---|---|
| 面板容器 | `QFrame`，固定 200×350，深色背景 `#37474f`，左侧 1px 分隔线 |
| 标题栏 | QHBoxLayout：`QLabel("快捷键")` + `QPushButton("×")` 关闭按钮 |
| 滚动列表 | `QScrollArea` + `QWidget` 容器 + `QVBoxLayout`（lazy populate） |
| 关闭按钮 | 20×20，hover 高亮，点击调用 `_hide_panel()` |

**交互逻辑**:
| 方法 | 行为 |
|---|---|
| `_toggle_panel()` | 齿轮按钮 `clicked` → 展开/收起面板 |
| `_show_panel()` | 调用 `_populate_shortcuts()` 解析 `.ini` 填充列表 → 显示面板 → `setMinimumWidth(520)` → `updateGeometry()` 触发 FlowLayout 重排 |
| `_hide_panel()` | 隐藏面板 → `setMinimumWidth(320)` → `updateGeometry()` |
| `gear_button.setCheckable(True)` | 齿轮按下态视觉反馈 |

**效果**: 打开快捷键面板后，ModCard 宽度从 320 扩展至 520，同一行的右侧卡片被右推，超出 ScrollArea 宽度的卡片自动换至下一行——每个卡片独立操作，互不影响。

### `src/mod_manager/ui/pages/home_page.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 3-12 | 移除 `QGridLayout` 导入 | 替换为 `FlowLayout` |
| 13 | 新增 `from ..widgets.flow_layout import FlowLayout` | 流式布局导入 |
| 79 | `QGridLayout(self.mod_container)` → `FlowLayout(self.mod_container, margin=8, h_spacing=8, v_spacing=8)` | 网格布局替换为流式布局 |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 31 | 移除 `MOD_GRID_COLS = 4` | 不再需要列数常量 |
| 192-196 | `clear_mod_grid` 移除 `_dismiss_popup` 检查 | 弹窗已不存在 |
| 200-212 | `rebuild_mod_grid` 简化 | 移除行列计算 `divmod`、`setRowStretch`/`setColumnStretch`，改为直接 `mod_grid.addWidget(card)` |

### `src/mod_manager/ui/styles.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 99-106 | 移除 `SHORTCUT_POPUP_STYLE` | 浮窗已不存在，样式内联到面板代码中 |


---

## v1.4.1 — 卡片背景色黑白切换

**日期**: 2026-05-13

### `src/mod_manager/ui/styles.py`

| 常量 | 旧值 | 新值 | 说明 |
|---|---|---|---|
| `CARD_DISABLED_BG` | `#2a2a2a` | `#1a1a1a` | 禁用状态更接近纯黑 |
| `CARD_ENABLED_BG` | `#f0f0f0` | `#ffffff` | 启用状态改为纯白 |

效果：ModCard 在 DISABLED 时显示深黑色背景，ENABLED 时显示白色背景，状态对比更加明显。


---

## v1.4.2 — 修复卡片 body 背景色不生效

**日期**: 2026-05-13

**问题**: ModCard 整体背景色设置后，只有 QLabel（名称、状态）的背景色生效，卡片其余区域（预览图周围、标签之间）显示系统默认灰白色。原因是 `body` 子 QWidget 未设置背景，其默认调色板覆盖了父级 ModCard 的背景。

**根因**: Qt 样式表中，父级 `ModCard { background: ... }` 只绘制 ModCard 自身的背景。子 QWidget 默认使用系统调色板，会覆盖父级背景。CSS 的 `QLabel { background: ... }` 规则仅影响 QLabel 子类，不影响普通 QWidget。

### `src/mod_manager/ui/widgets/mod_card.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 38 | `body = QWidget()` → `self._body = QWidget()` | 保存 body 引用以便 `refresh()` 中动态设置背景 |
| 78 | `outer.addWidget(body)` → `outer.addWidget(self._body)` | 对应变量名变更 |
| 212-213 | 新增 `bg = ...` + `self._body.setStyleSheet(...)` | `refresh()` 中根据 disabled 状态给 body 设置背景色 |


---

## v1.5.0 — 编辑页重构：行内导入头像 + 按钮样式统一

**日期**: 2026-05-13

### `src/mod_manager/ui/styles.py`

| 改动 | 说明 |
|---|---|
| `DELETE_BUTTON_STYLE` 从无边框透明文字改为有边框按钮 | 新增 `border: 1px solid #c62828`、`padding: 4px 10px`、`border-radius: 4px`，hover/pressed 状态叠加红色半透明背景，视觉上像真实按钮 |

### `src/mod_manager/ui/pages/editor_page.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 34-35 | 移除 `self.import_avatar_button` | 工具栏不再有全局"导入头像"按钮 |
| 37 | 列数 `QTableWidget(0, 4)` → `QTableWidget(0, 3)` | 从 4 列减为 3 列 |
| 38 | 列头 `("Image", "Name", "", "Edit File")` → `("Image", "Name", "Edit File")` | 合并后两列，同一列头 |
| 42-44 | 列伸缩模式调整 | Col 1 (Name) 唯一 Stretch，Col 0/2 ResizeToContents |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 102 | 移除 `eb.import_avatar_button.clicked.connect(...)` | 信号连接已删除 |
| 249-281 | `refresh_character_table` 重构 | Col 2 改为 `QWidget` + `QHBoxLayout`：左 `QPushButton("Import")` 导入头像 + 右 `QPushButton("Delete")` 删除角色，两个按钮共享 `DELETE_BUTTON_STYLE` |
| 344-354 | `import_character_avatar()` → `import_avatar_for(character)` | 接受 `Character` 参数直接操作指定角色，不再依赖 `selected_character`；对话框标题动态显示角色名 |


---

## v1.6.0 — 多游戏支持：游戏切换卡片 + 路径设置页

**日期**: 2026-05-14

### `src/mod_manager/config/constants.py`

| 改动 | 说明 |
|---|---|
| 新增 `GAME_NAMES = ("终末地", "鸣朝", "绝区零")` | 三款目标适配游戏 |

### `src/mod_manager/config/settings.py` — 多游戏配置重构

配置文件格式从 `{"main_folder": "..."}` 改为 `{"games": {...}, "active_game": "..."}`。

| 方法 | 说明 |
|---|---|
| `load_games()` | 返回 `dict[str, str]` |
| `save_game_folder(game, folder)` | 保存单个游戏文件夹 |
| `get_game_folder(game)` | 获取路径 |
| `load_active_game()` / `save_active_game(game)` | 活跃游戏读写 |
| `load_main_folder()` / `save_main_folder()` | 兼容旧接口 |

### 新增 `src/mod_manager/ui/widgets/game_card.py`

`GameCard(QPushButton)` — 平行四边形卡片，paintEvent 用 QPainterPath 绘制 16px 斜边，176×122（与角色卡片同高），选中蓝色/未选中深灰。

### 新增 `src/mod_manager/ui/pages/settings_page.py`

`SettingsPage` — 游戏路径设置页：标题 + Back + 三行（游戏名 + 文件夹按钮 + 路径显示）。

### `src/mod_manager/ui/pages/home_page.py`

| 改动 | 说明 |
|---|---|
| 新增 `game_cards_layout` | 工具栏左侧游戏卡片槽位 |
| 新增 `settings_button "⚙"` | Edit Characters 右侧齿轮按钮 |
| 移除 `choose_folder_button` / `path_label` | 被游戏切换替代 |

### `src/mod_manager/ui/main_window.py`

| 改动 | 说明 |
|---|---|
| `active_game` 替代 `main_folder` | 从 config 加载活跃游戏 |
| `main_folder` property | 从 `active_game` 动态查路径 |
| `_build_game_cards()` | 创建三个 GameCard，连接 `_switch_game` |
| `_switch_game(name)` | 切换活跃游戏并刷新 |
| `show_settings()` | 导航到设置页 |
| `_choose_game_folder(name)` | 设置页中选择文件夹 |
| 移除 `choose_main_folder` / `update_main_folder_label` | 功能迁移 |


---

## v1.6.1 — 游戏卡片支持背景图片 + 按钮布局调整

**日期**: 2026-05-14

### `src/mod_manager/ui/widgets/game_card.py`

| 改动 | 说明 |
|---|---|
| 新增 `image_path` 构造参数 | 接受背景图路径，`QPixmap` 加载失败时回退纯色 |
| `paintEvent` 改用 `setClipPath(path)` 裁剪 | 图片通过 `KeepAspectRatioByExpanding` 缩放后裁剪为平行四边形 |
| 选中态叠加 | 半透明白色 `rgba(255,255,255,30)` 增强选中视觉效果 |
| 文字阴影 | 黑色半透明阴影 `offset(1,1)` + 白色前景，确保在图片上可读 |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 126 | `GameCard(name)` → `GameCard(name, image_path=...)` | 传入 `resources/game_bg_{name}.png` |

### `src/mod_manager/ui/pages/home_page.py`

| 改动 | 说明 |
|---|---|
| 齿轮按钮移至 Edit Characters **左侧** | 布局变为 `[游戏卡片] [stretch] [⚙] [Edit Characters] [Add Mod] [↻]` |
| 移除工具栏末尾 stretch | 按钮组整体靠右 |


---

## v1.7.0 — Mod 预览图异步加载

**日期**: 2026-05-14

### 新增 `src/mod_manager/ui/workers.py`

`PreviewLoader(QThread)` — 后台线程逐张加载 QPixmap：
- 接收 `list[tuple[int, str|None]]`（索引 + 预览图路径）
- `preview_ready(idx, pixmap)` 信号：每加载完一张即发射
- `msleep(5)` 间隔：防止事件队列溢出
- 空路径自动跳过

### `src/mod_manager/ui/widgets/mod_card.py`

| 方法 | 说明 |
|---|---|
| `refresh()` | 预览图不再同步加载，改为显示 `"Loading..."` 占位 |
| `set_preview_pixmap(pixmap)` | Worker 回调：接收已加载的 QPixmap，缩放后更新预览 |
| `set_no_preview()` | 确无预览图时显示 `"No Preview"` |

### `src/mod_manager/ui/main_window.py`

| 改动 | 说明 |
|---|---|
| `clear_mod_grid()` | 先终止正在运行的 `PreviewLoader`（`quit()` + `wait()`），再清理卡片 |
| `rebuild_mod_grid()` | 卡片创建后立即添加到布局 → 收集预览路径 → 启动 `PreviewLoader` 后台线程 |
| `_on_preview_loaded(idx, pixmap)` | 信号回调，更新对应卡片预览图 |
| `_on_previews_done()` | Worker 完成后，将仍显示 `"Loading..."` 的卡片标记为 `"No Preview"` |

**效果**: 即使有上百个 MOD 文件夹，界面瞬间响应——卡片立即显示占位文字，预览图逐张在后台加载并更新，UI 线程不阻塞。


---

## v1.7.1 — 界面常驻置顶开关

**日期**: 2026-05-14

### `src/mod_manager/ui/pages/home_page.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 68-74 | 新增 `self.pin_button` (QPushButton "📌") | Checkable 按钮，复用 `GEAR_BUTTON_STYLE`，Tooltip "界面常驻置顶"，位于刷新按钮右侧 |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 102 | `hb.pin_button.toggled.connect(self._toggle_pin)` | 信号连接 |
| 135-139 | 新增 `_toggle_pin(checked)` | `setWindowFlag(Qt.WindowStaysOnTopHint, checked)` + `self.show()` 即时生效 |

**效果**: 点击 📌 按钮（选中态高亮），管理器窗口始终保持在其他应用上层；再次点击取消置顶，恢复普通 Z 序。


---

## v1.7.2 — 快捷键面板滚动条改为自定义圆角绘制

**日期**: 2026-05-14

**问题**: Qt `QScrollBar` 的 CSS `border-radius` 在不同平台/样式下不生效，滚动条手柄始终为矩形。

### `src/mod_manager/ui/widgets/mod_card.py`

| 改动 | 说明 |
|---|---|
| 新增 `RoundedScrollBar(QScrollBar)` | 自定义滚动条，`paintEvent` 用 `QPainter.drawRoundedRect(handle_rect, 4, 4)` 绘制圆角胶囊形手柄 |
| `setVerticalScrollBar(RoundedScrollBar())` | 替换默认滚动条 |
| 移除 20 行失效的 CSS 样式 | 简化为单行 `QScrollArea { background: transparent; border: none; }` |

**滚动条交互**:
- 默认：半透明白 `rgba(255,255,255,30)`
- Hover：`rgba(255,255,255,70)`
- 拖拽中：`rgba(255,255,255,115)`
- 手柄最小高度 30px，4px 圆角


---

## v1.7.3 — MOD 卡片切换状态后保持排序位置

**日期**: 2026-05-14

**问题**: 切换 MOD 禁用/启用时，文件夹重命名（添加/移除 `"DISABLED "` 前缀）改变 `safe_listdir` 的字母排序，卡片位置跳变。

### `src/mod_manager/services/mod_service.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 36 | 新增 `mods.sort(key=lambda m: m.display_name.lower())` | 按显示名（去除前缀）排序，切换状态后位置不变 |

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 226-233 | `toggle_mod` 不再调用 `rebuild_mod_grid()` | 改用 `self.sender()` 获取发射信号的卡片，`card.refresh(new_mod)` 原地更新，避免全量重建 |


---

## v2.0.0 — PySide6-Fluent-Widgets 重构

**日期**: 2026-05-14

### 概述

将原始 PySide6 控件 + 手写 QSS 全面迁移至 PySide6-Fluent-Widgets (qfluentwidgets)，采用 Fluent Design System 设计语言。

### 新增依赖

- `PySide6-Fluent-Widgets` (qfluentwidgets) — Microsoft Fluent Design 组件库

### 架构变更

| 旧 | 新 | 说明 |
|---|---|---|
| `QMainWindow` + `QStackedWidget` | `FluentWindow` | 内建 NavigationInterface 侧边栏 + stackedWidget |
| 页面通过 Back 按钮导航 | 侧边栏一键切换 | 移除 editor/settings 页面的 back_button |
| `QMessageBox` 模态弹窗 | `InfoBar` 非模态通知 + `Dialog` 确认框 | 操作反馈不阻塞 |

### 删除文件

- `src/mod_manager/ui/styles.py` — 全部 QSS 样式常量/函数，已被 Fluent 主题替代
- `src/mod_manager/ui/widgets/game_card.py` — 自定义平行四边形游戏卡片，已被 `SegmentedWidget` 替代
- `src/mod_manager/ui/widgets/flow_layout.py` — 自定义流式布局，已被 `qfluentwidgets.FlowLayout` 替代

### 页面变更

| 页面 | 变更 |
|---|---|
| **HomePage** | 从普通类 + `.build()` 改为 `QWidget` 子类；`GameCard` → `SegmentedWidget` 游戏选择器；表情/文字按钮 → `ToolButton` + `PrimaryPushButton`（FluentIcon.HOME/EDIT/ADD/SYNC/PIN/SETTING）；`FlowLayout` 改用 qfluentwidgets 版本 |
| **EditorPage** | 从普通类改为 `QWidget` 子类；移除 `back_button`；`新增角色` → `PrimaryPushButton(FluentIcon.ADD)`；`Import JSON` → `PushButton(FluentIcon.DOCUMENT)` |
| **SettingsPage** | 从普通类改为 `QWidget` 子类；移除 `back_button`；QFrame 逐行布局 → `SettingCardGroup` + `PushSettingCard`；新增 `folder_choose_requested` Signal 替代 dict 遍历按钮 |

### Widget 变更

| Widget | 变更 |
|---|---|
| **ModCard** | 基类从 `QFrame` 改为 `CardWidget`；移除全部 QSS（`mod_card_style`、`mod_state_style`、`GEAR_BUTTON_STYLE`、内联样式）；移除 `_ScrollStyle` 自定义滚动条绘制 |
| **GameCard** | 已删除 |
| **FlowLayout** | 已删除 |

### `main_window.py` 核心变更

- 基类 `FluentWindow`，`addSubInterface()` 注册三个页面到导航栏和 StackedWidget
- `_on_page_changed` 监听 `stackedWidget.currentChanged`，自动刷新当前页面数据
- `switchTo()` 替代手动 `setCurrentWidget()`
- 全部 `QMessageBox` → `InfoBar`（`success`/`warning`/`error`/`info`）+ `Dialog`（删除确认）
- 移除 `GameCard` 导入、`_build_game_cards()` 方法、`_game_cards` dict
- 移除 `styles.py` 导入，`char_button_style()` 调用改为内联边框样式

### `main.py` 变更

- 新增 `setTheme(Theme.DARK)` 全局暗色主题

### 保持不变

所有 services、models、config、utils、workers、tests 均未修改。


---

## v2.0.1 — 修复游戏切换 shiboken 类型转换报错

**日期**: 2026-05-15

### 问题

切换游戏时 SegmentedWidget 的 onClick 回调接收 QPushButton.clicked 传入的 `checked` 布尔值，覆盖 lambda 的默认参数，导致 `Signal(str).emit(False)` 触发 shiboken 类型转换错误。

### `src/mod_manager/ui/pages/home_page.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 45 | `lambda n=name:` → `lambda _checked=None, n=name:` | onClick 忽略首个布尔参数 |
| 96-97 | `set_active_game` 新增 `blockSignals(True/False)` | 程序化 setCurrentItem 时阻止递归信号 |


---

## v2.0.2 — 修复切换角色时 takeAt().widget() 报错

**日期**: 2026-05-15

**问题**: qfluentwidgets 的 `FlowLayout.takeAt()` 返回的是控件本身（`item.widget()`），而非标准 Qt API 的 `QLayoutItem`。`clear_mod_grid()` 中再调 `.widget()` 导致 `'QLabel' object has no attribute 'widget'` 错误。

### `src/mod_manager/ui/main_window.py`

| 行号 | 改动 | 说明 |
|---|---|---|
| 239-240 | `item = mod_grid.takeAt(0)` → `widget = mod_grid.takeAt(0)` | takeAt 直接返回控件，移除多余的 `.widget()` 调用 |
| 242 | `widget.deleteLater()` | widget 变量名同步调整 |


---

## v2.0.3 — 界面全局暗色调适配

**日期**: 2026-05-15

### `src/mod_manager/main.py`
- 新增全局暗色 `QPalette`：Window `#202020`、Base `#181818`、Text `#dcdcdc`、Button `#2a2a2a` 等，覆盖所有原生 Qt 控件

### `src/mod_manager/ui/pages/home_page.py`
- 页面背景 `#202020`
- 角色区域 QFrame 背景 `#2a2a2a` + 圆角 8px，移除 StyledPanel 边框
- 工具栏 QFrame 背景 `#252525` + 圆角 6px
- Mod 滚动区背景 `#1a1a1a`
- 状态标签灰色 `#999999`
- 角色横向滚动条优化：8px 高、圆角 4px、半透明白色手柄、hover 增亮、无箭头按钮

### `src/mod_manager/ui/pages/editor_page.py`
- QTableWidget 深色背景 `#1e1e1e`、浅色文字、深色网格线、深色表头

### `src/mod_manager/ui/widgets/mod_card.py`
- 启用状态绿色 `#66bb6a`，禁用状态红色 `#ef5350`
- 快捷键面板深色背景 `#1e1e1e` + 深色分隔线


---

## v2.1.0 — MOD 展示重构 + 仓库页面 + 隐藏角色 + 图标分游戏

**日期**: 2026-05-17

### 概述

重构 MOD 展示为轮播视图 + 网格视图双模式，新增仓库文件管理页面，角色显示/隐藏开关，图标按游戏分子目录，多项 UI 细节优化。

### MOD 展示重构

- **新增** `ui/widgets/mod_viewer.py` — `ModViewer` 组件：轮播视图（预览大图 + 左右箭头 + 底部略缩图 + 快捷键面板）+ 网格视图（FlowLayout 卡片）
- **新增** `ModService.enable_single_mod()` — 启用一个 MOD 并自动禁用同角色下其余 MOD
- **删除** `ui/widgets/mod_card.py` — 被 ModViewer 替代
- 轮播视图：左侧预览图 + 右侧快捷键面板（常驻，INI 解析），底部略缩图条（滚轮横向滚动）
- 网格视图：右上角 Add Mod/Refresh 按钮，点击卡片启用并返回轮播
- 启用 MOD 名称绿色 `#66bb6a`，禁用红色 `#ef5350`
- 无预览时显示拖拽上传区（虚线边框，拖入图片自动保存为 `preview.png`）

### 仓库页面

- **新增** `ui/pages/repo_page.py` — `RepositoryPage`，侧边栏 `FluentIcon.FOLDER` "Repository"
- **新增** `ConfigService` 仓库路径存取（`load_repo_folder` / `save_repo_folder`）
- 设置页新增"仓库路径" `SettingCardGroup` + `PushSettingCard`
- 文件列表：`QListWidget` 主题感知，显示文件夹（📁）和文件，多选支持
- 工具栏：移动 / 解压 / 删除 / 刷新按钮
- 移动弹出 `_CharPicker` 面板：游戏切换 + 角色头像卡片，点击移动文件
- 解压：`ExtractWorker` 后台线程，zip(py7zr)/rar(WinRAR)/7z(builtin) 三格式支持，同名文件夹冲突检测
- 删除：`shutil.rmtree`（文件夹）/ `os.remove`（文件）

### 隐藏角色开关

- **新增** `ConfigService` 隐藏角色存取（`load_hidden_characters` / `toggle_hidden_character`），按游戏分
- Editor 表格新增"Show"列，每行 `SwitchButton`，关闭后主页角色栏不显示
- 编辑器始终显示全部角色，确保可恢复

### 图标按游戏分子目录

- **新增** `GAME_ICON_DIRS` 常量：`{"终末地": "ZMD", "鸣朝": "MC", "绝区零": "ZZZ"}`
- `character_icon_path(name, game_name)` 根据游戏名路由到子目录
- `ensure_app_directories()` 自动创建三个游戏图标子目录
- `CharacterService` 方法新增 `game_name` 参数

### 角色列表优化

- 表格 5 列：Image / Name / Mods / Show / Edit File，`Interactive` 模式可拖动列宽
- Mods 列显示角色文件夹下的 MOD 数量
- 工具栏新增游戏切换 `SegmentedWidget`，编辑器独立于主页切换游戏
- 删除确认使用 `Dialog`

### UI 细节

- 角色栏：纯头像卡片（72×72），左右箭头按钮滚动，鼠标滚轮横向滚动
- 左侧栏：Home → "MOD"，Editor → "Characters"
- 设置页标题：22px 加粗，主题感知颜色
- 深色/浅色主题切换开关正常运作
- 置顶按钮改为 `SwitchButton`
- 主页工具栏精简：游戏选择器 + 置顶开关
- `_DropPreviewArea`、`_GridCard`、略缩图文字等主题感知

### 修复

- `FlowLayout.takeAt()` 返回控件本身而非 `QLayoutItem` 的兼容问题（多处）
- `SegmentedWidget.onClick` 接收布尔值导致 shiboken 类型转换错误
- 多选解压时 `file_list.clear()` 导致迭代中的 `QListWidgetItem` 被删除
- WinRAR 不在 PATH 中的错误（自动搜索安装目录）
- `_CharAvatarCard.clicked` 与 `CardWidget.clicked` 信号签名冲突


---

## v2.2.0 — 游戏开关 + 新增游戏 + 多项优化

**日期**: 2026-05-17

### 新增游戏
- 崩坏:星穹铁道（图标目录 `icons/SR`）、原神（图标目录 `icons/YS`）
- `GAME_ICON_DIRS` 新增 SR、YS 映射

### 游戏开关
- 设置页新增"游戏开关"分组，每个游戏一个 `SwitchSettingCard`
- 关闭后 Home / Characters / 仓库移动弹窗 不显示该游戏
- `ConfigService.load_game_enabled()` / `save_game_enabled()`
- 关闭当前使用的游戏时自动切换到第一个启用的游戏

### 预览图简化
- `find_preview_image()` 只识别 `preview.png`，不再回退到其他图片

### UI 优化
- 设置页包 `ScrollArea`，内容溢出时滚动，背景透明
- 仓库移动弹窗游戏切换从 `SegmentedWidget` 改为 `ComboBox` 下拉框
- 无图标的角色/头像文字根据 `isDarkTheme()` 变色（主页字符栏、编辑器表格、仓库移动弹窗）
- 角色栏高度适配：`char_scroll` 动态高度调整

### 修复
- WinRAR 解压自动搜索安装目录（PATH + Program Files）
- `_CharAvatarCard.clicked` 与 `CardWidget.clicked` 信号签名冲突修复
- `mouseReleaseEvent` 返回提前避免父类无参 `clicked.emit()`
- 应用图标使用圆角版 `favicon.ico`

---

## v2.2.1 — 预览图查找增加父目录回退

**日期**: 2026-05-27

### 问题

部分 MOD 包的 `preview.png` 放在 MOD 文件夹的父目录下（如 `角色文件夹/preview.png` 而非 `角色文件夹/MOD文件夹/preview.png`），导致 `find_preview_image()` 查找失败。

### `src/mod_manager/utils/filesystem.py`

- `find_preview_image()` 新增父目录回退：优先查找 mod 文件夹内的 `preview.png`，找不到时回退到父目录查找

### `src/mod_manager/ui/widgets/mod_viewer.py`

- 新增 `_ShortcutScrollBar(QScrollBar)` — 自定义快捷键面板滚动条，`paintEvent` 用 `QPainter.drawRoundedRect` 绘制 4px 圆角胶囊手柄
- 默认半透明 `rgba(255,255,255,45)`，hover/拖拽时加亮 `rgba(255,255,255,100)`
- `shortcut_list` 改用 `_ShortcutScrollBar` 替代默认滚动条，避免 CSS `border-radius` 跨平台不生效问题

### MOD 删除功能 + 标题栏按钮重排

- 轮播视图标题栏新增 `delete_btn`（`FluentIcon.DELETE`），点击发射 `delete_mod_requested` 信号
- 标题栏布局改为：左 stretch + 名称居中 + 右 stretch + 删除按钮 + 网格按钮
- `ModService` 新增 `delete_mod()` 静态方法，调用 `shutil.rmtree` 删除 MOD 文件夹
- `MainWindow._delete_current_mod()` — 确认对话框 → 删除 → 刷新，使用 `Dialog` 确认

### 快捷键编辑功能

- `ShortcutEntry` 新增 `ini_path`、`section_index`、`section_name`、`raw_key` 字段，追踪快捷键来源
- `ini_parser.py` 新增 `_human_to_raw()`（`Ctrl+7`→`ctrl no_shift no_alt 7`）和 `update_key_in_ini()`（定位 section 写回 INI）
- 快捷键面板 key 值改为 `_ClickableLabel`，点击弹出 `QInputDialog` 编辑 → 写回 INI → 刷新

### 性能优化（大量 MOD 场景）

- **延迟网格重建**：`set_mods()` 不再同时重建网格视图，仅标记 `_grid_dirty`，切换到网格时才重建
- **异步缩略图**：`_Thumbnail` 不再在 `__init__` 同步加载 `QPixmap`，改为 `PreviewLoader` 后台线程逐张加载
- **异步网格卡片预览**：`_GridCard` 同步改为异步，通过 `PreviewLoader` 加载预览图
- **快捷键缓存**：`_populate_shortcuts()` 缓存解析结果至 `_shortcut_cache`，切换 MOD 时避免重复解析 INI
- 切换角色时自动终止正在运行的 PreviewLoader，避免旧任务堆积


---

## v2.3.0 — 角色快捷键解析优化

**日期**: 2026-08-07

**背景**: 对照 `test/ZZ/` 下全部 MOD 文件夹（蕾米埃尔 / 维琳奈 系列，共 18 个 INI）逐一分析 `[Key...]` 节后发现：鼠标辅助按键（`VK_LBUTTON`/`VK_RBUTTON`）被当作快捷键展示、`DISABLED_BACKUP_*.ini` 备份文件覆盖了真实绑定、多 `key=` 节只保留最后一个键、方向键等无法正确写回 INI。本次全面重写 `ini_parser.py` 的快捷键解析部分。

### `src/mod_manager/utils/ini_parser.py`

- **过滤鼠标按键**：`_is_mouse_key()` 识别 `VK_LBUTTON`/`VK_RBUTTON`/`VK_MBUTTON`（含带修饰键的 `Alt+Mouse Left`），解析时跳过。清除菜单类 MOD 中 `hold`/`HoldShape`/`ClickedSlot`/`MouseDrag`/`mouse_clicked` 等鼠标辅助噪音
- **跳过备份 INI**：`find_ini_files()` 用 `_BACKUP_FILE_RE` 过滤 `DISABLED_*` / `BACKUP_*` 开头的文件，修复 `[DaisyMeow]Velina Lune Bride Fix` 中备份文件靠前排序、去重后顶掉真实 `Velina.ini` 绑定的问题
- **多 key 支持**：`_parse_key_swaps()` 改为收集节内全部 `key = ...` 行（`[KeyHold]` 同时绑定左右键的场景），每个键生成一条 `ShortcutEntry`
- **`no_modifiers` 处理**：加入 `_MODIFIER_MAP`，不再依赖 token 顺序侥幸命中；`_humanize_key()` 改为"首个真实按键胜出"逻辑，占位符不抢键位
- **标签人性化**：新增 `_shortcut_label()`——`[Key$X]`/`[KeySwapN]` 取 `$变量`，其余节取节名；`ResetPosition` 不再显示为 `img_x`，`KeySwapBody` 不再显示为 `bod`；首字母大写、`_`/`.` 分隔符转空格
- **键位映射扩充**：新增 `vk_insert`、`vk_f1~f12`、`vk_oem_1~7`、左右 Ctrl/Shift/Alt、`vk_capital` 等；未知 `vk_*` 回退为 `_vk_to_human()`（`vk_insert`→`Insert`），不再输出 `VK_INSERT` 式裸码
- **编辑写回闭环**：`_HUMAN_TO_RAW` 反向映射 + `_human_to_raw()` 支持方向键/特殊键，修复 `Ctrl+↑` 编辑后写成 `no_ctrl no_shift no_alt ↑` 而非 `VK_UP` 的坏数据问题；`update_key_in_ini()` 同步更新节内全部 `key=` 行，且找不到 `key=` 行时抛 `ValueError` 而非静默

### `tests/test_utils.py`

- 新增 `TestHumanizeKey`（no_modifiers / 大小写混用 / 未知 vk 回退 / 下划线未绑定）
- 新增 `TestHumanToRawRoundTrip`（方向键、Space、Num0 写回 `VK_*`）
- 新增 `TestParseShortcuts`（鼠标过滤、备份文件跳过、多 key 逐条产出、`$active == 0` 过滤、标签规则）
- 新增 `TestUpdateKeyInIni` 多 key 节全量更新、无 `key=` 节抛错用例；`tests/` 目录 gitignored，本地 `pytest tests/` 共 60 项全部通过


---

## v2.4.0 — MOD 界面拖拽压缩包自动解压导入

**日期**: 2026-08-07

**背景**: 用户希望在 MOD 界面直接拖入 `.zip / .7z / .rar` 压缩包即可安装 MOD。原「Add Mod」按钮只是把压缩包**复制**进角色目录，而 `list_mods` 只把子文件夹识别为 MOD，复制进去的压缩包永远不会出现在列表里，功能无效。本次实现：拖拽（及 Add Mod 按钮）→ 后台线程解压到当前角色目录 → 网格刷新；原压缩包保留在原位置不动。已确认三项行为决策：**智能解压**（单顶层文件夹直接成为 MOD，多条目/散装包进同名文件夹）、**重名冲突跳过并提示**、**Add Mod 按钮一并改造**。

### 新增 `src/mod_manager/utils/archives.py`（纯解压引擎，无 Qt 依赖）

- `ARCHIVE_EXTS = {".7z", ".zip", ".rar"}`
- `extract_archive(archive_path, dest_dir)` 按扩展名分发：
  - `.7z`：惰性 `import py7zr` → `SevenZipFile(...).extractall()`
  - `.rar`：`_find_rar_tool()` 自动定位 UnRAR / WinRAR / 7-Zip（`shutil.which` + Program Files 常见路径），按工具组命令（UnRAR `x -y`、WinRAR `x -o+ -y`、7z `x -y -o<dest>`），`subprocess.run(check=True)`；找不到工具抛 `FileNotFoundError`（带中文提示）
  - `.zip`：`zipfile.ZipFile(..., metadata_encoding="utf-8").extractall()`，捕获 `UnicodeDecodeError` 后用 `metadata_encoding="gbk"` 重试，兼容中文 Windows 制作的 GBK 文件名压缩包

### `src/mod_manager/services/mod_service.py`

- 删除无效的 `import_mod_archives`（复制实现），新增 `extract_single_archive(character, archive_path) -> str | None`：
  - 校验角色目录 / 文件存在 / 扩展名
  - `tempfile.TemporaryDirectory()` 解压 → 智能布局：单顶层目录直接 `shutil.move` 移入角色目录成为 MOD；多条目/单文件则包进「压缩包名」同名文件夹逐条移入
  - **冲突检查在任何写入之前**：`os.path.exists`（NTFS 大小写不敏感，天然覆盖 `MyMod` vs `mymod`）命中即返回「已存在同名文件夹: X」，不覆盖、不自动改名
  - 用 `shutil.move` 而非 `os.rename`（临时目录在 C 盘、角色目录可能在其他盘，避免 `EXDEV`）
  - 包裹分支局部 try/except，失败先清理目标再抛，避免残留半个 MOD
- 新增模块级 `_sanitize_folder_name`：剔除 `<>:"/\|?*` 与首尾点/空格，空回退 `"MOD"`，Windows 保留名（`CON`/`NUL`/`COM1-9`/`LPT1-9`）加 `_` 前缀

### `src/mod_manager/ui/workers.py`

- 重构 `ExtractWorker.run()`：内联格式分发替换为调用 `archives.extract_archive`（仓库页获得 7-Zip 兜底 + GBK zip 支持），删除 `_find_winrar()`
- 新增 `ModImportWorker(QThread)`：信号 `progress(str)/error(str)/finished()`，逐个压缩包调 `extract_single_archive`，成功发 progress、失败/跳过发 error

### `src/mod_manager/ui/widgets/mod_viewer.py`

- 新增信号 `archive_dropped = Signal(list)`；`ModViewer` 启用 `setAcceptDrops(True)`，实现 `dragEnterEvent/dragMoveEvent/dropEvent`，仅接受扩展名为 `.7z/.zip/.rar` 的本地文件 URL；拖到整个网格（含卡片与空白区）均生效

### `src/mod_manager/ui/main_window.py`

- 接线 `mod_viewer.archive_dropped → _on_archive_dropped`
- 新增 `_start_mod_import(character, paths)`：持有 `self._mod_import_worker` 引用防 GC，**`isRunning()` 并发守卫**防连拖两次竞争；progress→InfoBar 成功、error→InfoBar 警告、finished→`rebuild_mod_grid()` 刷新
- 重写 `add_mod_files`：「Add Mod」按钮改为文件选择后走同一解压导入流程（不再复制）

### `src/mod_manager/config/constants.py`

- `ARCHIVE_FILTER` 由 `*.zip *.rar *.7z *.tar *.gz` 收敛为 `*.zip *.rar *.7z`，与导入能力对齐

### 依赖声明

- `requirements.txt` 与 `pyproject.toml` 均追加 `py7zr>=1.0`（此前仅为环境中的未声明运行时依赖；本会话中 requirements.txt 曾被意外删除，已按原内容恢复并追加）

### 测试

- 新增 `tests/test_archives.py`：zip 往返、GBK 文件名 zip 还原（字节级构造无 UTF-8 标志的包）、不支持扩展名抛 `ValueError`、7z 往返、rar 往返（Rar.exe 建包 + 自动定位工具解压）
- 扩展 `tests/test_services.py`：`extract_single_archive` 单顶层目录直达 / 多条目包裹 / 单文件包裹 / 冲突跳过 / 大小写冲突 / 不支持格式 / 空压缩包 / 原压缩包未被修改，共 8 个用例
- 本地 `pytest tests/` 共 **73 项全部通过**（tests/ 目录 gitignored）


---

## v2.4.1 — MOD 界面三项交互优化

**日期**: 2026-08-07

**背景**: 三项 UI 调整：(1) MOD 界面工具栏新增「打开角色文件夹」按钮；(2) 设置页游戏路径仅在其游戏开关开启时展示；(3) 游戏切换按钮由固定宽度均分改为等宽胶囊、随开启游戏数量向后延伸。

### 新增 `src/mod_manager/ui/widgets/game_selector.py`

- `GameSelector(QWidget)`：一排等宽 `PillPushButton` 的游戏切换条，取代 `SegmentedWidget`
  - **等宽**：所有按钮取相同固定宽度（按已显示游戏名中最宽者计算，最小 80px），长度一致
  - **内容自适应**：容器按内容收缩，不拉伸填满工具栏；每多开一个游戏，胶囊条就向后多一个等宽段
  - 按钮 `setCheckable + setAutoExclusive`，高亮当前游戏；`game_selected` 信号、`set_games()` / `set_active_game()` 接口与旧 SegmentedWidget 保持一致

### `src/mod_manager/ui/pages/home_page.py` / `editor_page.py`

- 游戏选择器由 `SegmentedWidget` 替换为 `GameSelector`（MOD 界面与角色列表界面均生效），`set_games` / `set_active_game` 内部调用同步更新

### `src/mod_manager/ui/widgets/mod_viewer.py`

- 工具栏在「Add Mod」与「刷新」之间新增 `folder_btn`（`FluentIcon.FOLDER`，tooltip「打开角色 MOD 文件夹」）
- 新增信号 `open_folder_requested = Signal()`

### `src/mod_manager/ui/main_window.py`

- 接线 `open_folder_requested → _open_mod_folder`：取当前选中角色，`os.startfile(character.path)` 在资源管理器中打开其 MOD 文件夹；无角色则 InfoBar 提示，失败抛错误 InfoBar

### `src/mod_manager/ui/pages/settings_page.py`

- 游戏路径卡片初始 `setVisible(False)`，仅在对应游戏开关开启时展示
- 游戏开关 `checkedChanged` 现在直接驱动该游戏路径卡的显隐（`_on_game_switch_toggled`），同时照常发出 `game_enabled_changed`
- `set_game_enabled()` 同步设置开关状态与路径卡显隐，进入设置页刷新（`_refresh_settings_paths`）时保持一致

### 验证

- 无头（`QT_QPA_PLATFORM=offscreen`）冒烟：GameSelector 等宽（84px）、5 游戏按钮、active 高亮、页面正常构建、设置页路径卡随开关显隐
- `pytest tests/` 73 项全部通过；`main_window` 导入正常


---

## v2.4.2 — 界面透明化与角色列表表头/宽度调整

**日期**: 2026-08-07

### `src/mod_manager/ui/pages/editor_page.py`

- 角色列表（Characters 页）顶部的工具栏容器由 `CardWidget` 改为透明 `QWidget`，与 MOD 界面一致
- 表头改为中文：`Image→头像`、`Name→角色姓名`、`Mods→模组数量`、`Show→展示`、`Edit File→角色管理`
- 列宽适配窗口：角色姓名列改用 `QHeaderView.Stretch` 自适应剩余宽度，其余固定列收窄（头像 100 / 模组数量 90 / 展示 90 / 角色管理 360），整表随窗口伸缩，默认窗口下无需横向滚动即可看到右侧操作按钮

### `src/mod_manager/ui/pages/home_page.py`

- 游戏切换按钮整体下移：工具栏容器顶部内边距 `6 → 12`，使按钮行在「页顶 ↔ 角色切换表」之间更居中（容器为透明 `QWidget`）


---

## v2.4.3 — 默认启用浅色主题

**日期**: 2026-08-07

### `src/mod_manager/main.py`

- 移除启动时强制 `setTheme(Theme.DARK)`，改用 qfluentwidgets 默认主题（浅色）
- 设置页的「深色主题」开关仍可切换，选择会被 qfluentwidgets 持久化记忆，重启后保留


---

## v2.4.4 — 新增「MOD 贴图坐标缓冲修复工具」

**日期**: 2026-09-27

### `tools/fix_texcoord_stride.py`（新增文件）

- 新增命令行工具，用于检测并修复绝区零（ZZZ）MOD 中被截断的贴图坐标（texcoord）顶点缓冲，不在应用启动流程中调用，纯离线使用
- 背景：当前游戏版本头部 texcoord 顶点缓冲为 **20 字节/顶点**，布局为 `[0]` COLOR(R8G8B8A8)、`[4]` TEXCOORD0(R16G16_FLOAT，漫反射 UV)、`[8]` TEXCOORD1(R32G32_FLOAT)、`[16]` TEXCOORD2(R16G16_FLOAT，光照图 UV)
- 症状成因：该缓冲曾被改写成 **8 字节/顶点**（仅保留尾部 4 字节 = 光照图 UV，前 4 字节填 COLOR 残值），着色器仍按偏移 4 读取 TEXCOORD0，于是用光照图坐标去采样漫反射贴图，表现为「模型头发/皮肤贴着别的贴图」。贴图 hash 全部正确、修复工具无效、只有部分部件异常，都是这个原因
- `scan` 子命令：按三重判据定位损伤——①资源被 `vb1 =` 引用（`vb1` 引用按 MOD 目录跨 ini 汇总，因为 XXMI 会把一个 MOD 拆成多个 ini，资源定义与绑定常分处不同文件）②声明步长为 8 ③顶点数与同 MOD 的 40 字节位置缓冲一致；输出推断顶点数、期望字节数、尾部 UV 有效率等证据
- `fix` 子命令：用同顶点数、步长 20 的完好缓冲（donor，可为其他 MOD 的 `.buf`，或 3DMigoto FrameAnalysis 的 `vb1=<hash>` 转储 `.buf`）重建；写入前逐顶点校验 donor 的光照图通道与损坏文件残留的尾部通道是否一致（阈值 99%），以确认是同一网格、避免写坏数据；默认只演练，`--apply` 才写入
- 写入安全性：自动生成 `<文件名>.stride8_broken` 与 `<ini>.before_uvfix` 备份；同时把 ini 中对应资源的 `stride = 8` 改写为 `stride = 20`；重建时只从 donor 取 COLOR/TEXCOORD0/TEXCOORD1，光照图槽位仍取损坏文件自身的原始字节，保留该 MOD 自带的光照图 UV
- 验证结果：以完好缓冲作 donor 重建得到的文件与权威文件**逐字节一致**；对 `E:\XXMI Launcher\ZZMI\Mods\ModList` 全库扫描命中 6 处（全部位于 `格莉丝` 目录，其他角色 MOD 无误伤），初版基于「前 4 字节是否为 0」的判据曾产生 281 处假阳性（把 `vb2` 的 Blend 缓冲误判），已改为上述语义判据


---

## v2.4.5 — 仓库整理：临时文件清理 + 应用图标替换 + 文档归位

**日期**: 2026-10-02

**背景**: 多轮开发在根目录留下了临时调试脚本与 PyInstaller 构建产物（`build/` 与 `dist/` 合计约 176 MB），`assets/` 下旧图标与尚未启用的新图标并存，项目缺少根目录 `README.md`；同时 `docs/` 被 `.gitignore` 忽略，经实测 git 索引确认架构文档**实际从未入库**。本次统一整理，未改动任何 `src/` 业务代码。

### 删除文件（临时文件与构建产物）

| 文件 | 说明 |
|---|---|
| `_tmp_check.py` | 探查 qfluentwidgets `SwitchButton` 属性的临时调试脚本，与更早已删除的 `_smoke.py` / `_geo.py` / `_geo2.py` 同类残留 |
| `.pytest_cache/` | pytest 运行缓存（5 个文件），未入库，下次运行测试自动重建 |
| `__pycache__/` × 7 目录 | 共 29 个 `.pyc`；其中 `ui/__pycache__/styles.cpython-313.pyc`、`ui/widgets/__pycache__/flow_layout.cpython-313.pyc`、`ui/widgets/__pycache__/game_card.cpython-313.pyc` 是 v2.0.0 已删除源文件的**过期字节码** |
| `build/` | PyInstaller 构建中间产物，16 个文件约 23.8 MB，可由 `MOD Manager.spec` 重新生成 |
| `dist/` | PyInstaller 打包产物，365 个文件约 152 MB，可重新生成 |
| `docs/chara_list.json` | 与根目录 `chara_list.json` 逐字节相同的冗余副本 |
| `docs/WW_Characters.json` | 鸣朝角色名单数据（属数据而非文档），且未入库 |

### 新增 `README.md`（项目根目录）

- 补齐此前完全缺失的仓库首页：功能概览、conda 环境要求、从源码运行、运行测试、PyInstaller 打包、目录结构树、分层架构表
- 结尾链接 `docs/framework.md`（详细架构）、`version.md`（逐版本改动）、`CLAUDE.md`（协作约定）
- 归类原则落地：`README.md` 留在项目根目录，其余项目文档统一存放于 `docs/`

### 应用图标替换

- 新增 `assets/icon.png` — 由 `assets/Gemini_Generated_Image_jq615jjq615jjq61.png`（1024×1024）改名而来，图片内容不变，仅清理自动生成的杂乱文件名；该路径原本即为入库路径，替换后继续入库
- `assets/favicon.ico` — 用新图标重新生成多尺寸 ICO（16/24/32/48/64/128/256 共 7 档，122,955 字节，原文件约 4 KB 单尺寸）
- 生效范围：`ui/main_window.py:138` 的 `self.setWindowIcon(QIcon(window_icon_path()))` 与 `MOD Manager.spec:35` 的 `icon='assets/favicon.ico'` 均指向该文件，因此**开发运行的窗口图标与 PyInstaller 打包产物的可执行文件图标同时更新**，无需改动任何代码
- 回收站：旧 `assets/favicon.ico` 与旧 `assets/icon.png`（510×529 旧星形图）已移入回收站，可从回收站还原；注意 `assets/icon.png` 是已入库路径，下次提交将体现为内容替换而非删除

### `.gitignore`

- 移除 `docs/` 忽略规则，使 `docs/framework.md` 能随代码入库（实测原索引中不含任何 `docs/` 条目）
- 新增一行注释，说明 `test/` / `tests/` / `resources/` / `assets/` 为本地上传素材而屏蔽，`docs/` 属项目文档不可加入
- `test/`（含 NSFW 模组素材）、`tests/`、`resources/`、`assets/` 的忽略状态保持不变

### 说明与后续

- 本次仅涉及文件增删与 `.gitignore`，`src/` 下代码零改动，`pytest tests/` 结果不受影响
- 待改进项：`pyproject.toml` 仍缺 `[tool.pytest.ini_options]`，各测试模块各自依赖 `sys.path.insert(0, "src")` 定位源码包（详见 `docs/framework.md` 的「可改进点」）


---

## v2.4.6 — CLAUDE.md 中文化 + 文档统一归入 docs/ + 文档与实际代码对齐

**日期**: 2026-10-02

**背景**: 三项要求：(1) 协作文档 `CLAUDE.md` 原为全英文，需改为中文；(2) 除 `README.md` 与 `CLAUDE.md` 外，其余文档统一归入 `docs/`；(3) 核查 `CLAUDE.md` 的技术描述是否仍与代码一致。核查后发现其多处内容停留在 v2.0.0 之前，若只做翻译会把过时信息一并中文化，故同时修正。

### 文档归类

- `version.md` → `docs/version.md`：使用 `git mv` 移动以保留 Git 历史，`git status` 显示为 `RM version.md -> docs/version.md`
- 归类结果：根目录仅保留 `README.md` 与 `CLAUDE.md` 两份文档，项目文档全部位于 `docs/`（`framework.md` 架构分析、`version.md` 版本记录）
- 同步更新所有指向 `version.md` 的路径引用：`CLAUDE.md` 的 `./version.md` → `./docs/version.md`（3 处）、`README.md` 的链接与目录树、`docs/framework.md` 的目录树

### `CLAUDE.md` 全文中文化

- 原文所有英文段落、表格、标题与说明全部改写为中文，章节结构（环境 / 常用命令 / 强制改动记录 / 架构）保持不变
- 「常用命令」新增 PyInstaller 打包命令：`conda run -n Mod_Manager pyinstaller "MOD Manager.spec" --noconfirm`
- 新增「文档归类」小节，明确 `README.md`、`CLAUDE.md` 留在根目录、其余文档归 `docs/`
- 「强制改动记录」章节的目标路径由 `./version.md` 改为 `./docs/version.md`，模板格式与 `version.md` 实际使用的风格对齐（`## vX.Y.Z — 标题` + `**日期**`）

### 修正 `CLAUDE.md` 中已过时的技术描述

| 位置 | 原文（过时） | 修正后 | 依据 |
|---|---|---|---|
| 分层概览 | `models/` 仅列 `Character`、`ModEntry`、`ImportResult` | 补 `ShortcutEntry` | `models/__init__.py` 的 `__all__` |
| Fluent 控件 | 游戏切换用 `SegmentedWidget` | 改用 `GameSelector`（等宽胶囊条） | v2.4.1 新增 `ui/widgets/game_selector.py`；`home_page.py:45`、`editor_page.py:41` 均引用 |
| Fluent 控件 | 「Dark theme applied via `setTheme(Theme.DARK)` in `main.py`」 | 默认浅色主题，由设置页开关调用 `setTheme(Theme.DARK/LIGHT)` | v2.4.3 已移除 `main.py` 的强制设置；现仅 `settings_page.py:123` 调用 |
| 数据流 / 关键文件 | 预览图「falling back to any image file」 | 只识别 `preview.png`，MOD 文件夹内找不到时回退到父目录 | v2.2.0 取消任意图片回退、v2.2.1 新增父目录回退；实现见 `utils/filesystem.py:39-44` |
| 数据流 | 角色图标位于 `resources/icons/<name>.png` | `resources/icons/<游戏子目录>/<名称>.png` | v2.1.0 引入 `GAME_ICON_DIRS` 按游戏分子目录 |
| 关键文件 | 页面仅列 `HomePage`、`EditorPage`、`SettingsPage` | 补 `RepositoryPage` | v2.1.0 新增；`main_window.py:120,134` 实例化并注册导航 |
| 关键文件 | `ModCard(CardWidget)` 作为 MOD 卡片 | `ModViewer` 才是展示核心；`ModCard` 自 v2.1.0 起已是无人引用的遗留组件 | 全项目检索 `ModCard` 仅命中其自身定义（`mod_card.py:24`）与历史记录 |
| 关键文件 | 未提及 `utils/archives.py` | 补充解压引擎说明 | v2.4.0 新增 |
| 数据流 | 「User selects a main folder」单目录模型 | 改为「在设置页为每款游戏指定主文件夹」 | v1.6.0 起为多游戏独立路径 |

### 更新 `README.md` 与 `docs/framework.md` 的目录树

- 两份文档的目录结构树同步为当前真实结构：新增 `README.md`、`CLAUDE.md`、`MOD Manager.spec`、`docs/`（含 `framework.md`、`version.md`）、`tools/` 节点
- `docs/framework.md` 补充此前缺失的条目：`ui/widgets/game_selector.py`、`ui/widgets/mod_card.py`（标注为遗留）、`utils/archives.py`、`tests/test_archives.py`
- `docs/framework.md` 中 `main.py` 的注释由「QApplication + setTheme(Theme.DARK) 启动入口」修正为「QApplication 启动入口（默认浅色主题）」；`workers.py` 说明补上 `ModImportWorker`
- `README.md` 的「相关文档」链接由 `version.md` 更新为 `docs/version.md`

### 说明

- 本次为纯文档变更，`src/` 下代码零改动
- 已核实但仍留在根目录的非文档文件及其理由：`chara_list.json`（批量导入用的数据文件，实际由文件对话框选取）、`mod_manager_config.json`（`paths.config_path()` 固定指向项目根，移动会导致配置读写失效）、`MOD Manager.spec`（PyInstaller 配置，其中的相对路径按 spec 所在目录解析，移动会导致打包找不到 `assets/`、`resources/`）
- 遗留问题：`mod_manager_config.json` 虽已写入 `.gitignore`，但历史上已被提交且当前仍在 Git 索引中（`git ls-files` 可查到），其中含本机绝对路径。如需彻底移出版本库，应执行 `git rm --cached mod_manager_config.json`


---

## v2.4.7 — 配置文件迁入 config/ 并改为运行时自动创建 + 移除 chara_list.json

**日期**: 2026-10-02

**背景**: 两项要求：(1) `chara_list.json` 可以删除；(2) `mod_manager_config.json` 属应用运行时自动生成的用户状态，不该散落在项目根目录，应改为在 `config/` 子目录下创建，且该目录不存在时自动创建。

上一版 v2.4.6 曾把「`paths.config_path()` 固定指向项目根，移动会导致配置读写失效」列为保留在根目录的理由 —— 该理由基于当时的实现，本次通过改造代码推翻了它。同时发现配置路径在**两处各自拼接**（`paths.config_path()` 与 `ConfigService._config_path()`），改动其一不会影响另一处，本次一并收敛为单一来源。

### 新增配置目录常量与路径函数

- `src/mod_manager/config/constants.py` — 新增 `CONFIG_DIR = "config"`（置于 `CONFIG_FILE` 之前）
- `src/mod_manager/config/__init__.py` — 导出 `CONFIG_DIR`（import 列表与 `__all__` 各补一项）
- `src/mod_manager/utils/paths.py`
  - 新增 `config_dir()` → `base_dir()/config`
  - `config_path()` 改为返回 `config_dir()/mod_manager_config.json`，并在返回前执行 `os.makedirs(config_dir(), exist_ok=True)` —— **目录缺失时自动创建**，这正是应用首次运行时的情况
  - `ensure_app_directories()` 增加 `config/` 目录的创建，与 `assets/`、`resources/icons/` 保持一致
- `src/mod_manager/utils/__init__.py` — 导出 `config_dir`

### 消除配置路径的重复实现

- `src/mod_manager/config/settings.py` — `ConfigService._config_path()` 由 `os.path.join(base_dir(), CONFIG_FILE)` 改为直接调用 `paths.config_path()`；import 从 `base_dir` 改为 `config_path`，并移除不再使用的 `CONFIG_FILE`
- 效果：配置路径此前由两处独立拼接，现在只有 `paths.config_path()` 一个来源，新增的 `config/` 目录规则对读写两侧同时生效

### 文件迁移与删除

- `mod_manager_config.json`（项目根）→ `config/mod_manager_config.json`：已迁移，原有配置完整保留（3 个游戏路径、仓库目录、`active_game`、9 个鸣朝隐藏角色、角色浏览状态全部验证可正常读出）
- 执行 `git rm --cached mod_manager_config.json` 将该文件移出 Git 索引 —— 它此前虽写入 `.gitignore` 却早已被跟踪，导致本机绝对路径进入了公开仓库
- `chara_list.json`：已放入回收站（可从回收站还原）
- `MOD Manager.spec` — `datas` 由 `[('assets', 'assets'), ('resources', 'resources'), ('chara_list.json', '.'), ('mod_manager_config.json', '.')]` 收敛为 `[('assets', 'assets'), ('resources', 'resources')]`：前两者一个已删除、一个属用户本地状态不该随发行版分发，若不同步移除会导致打包失败

### 验证

- 调用 `config_path()` → 返回 `D:\Project\Mod Manager\config\mod_manager_config.json`，文件存在
- `ConfigService` 读取迁移后的配置：`games` / `active_game` / `repo_folder` / `hidden_characters` 全部正确，确认迁移零丢失
- 模拟首次运行（临时移走整个 `config/` 目录后调用 `config_path()`）：目录被自动重建，随后还原成功
- `git check-ignore -v config/mod_manager_config.json` → 命中 `.gitignore:32`，确认迁移后仍被忽略（该规则不带斜杠，可匹配任意层级）
- `conda run -n Mod_Manager python -m pytest tests/ -q` → **73 passed**
- 全项目检索确认已无 `chara_list` 残留引用（`docs/version.md` 中的历史记录除外）；`tests/` 原本就不涉及配置路径，故不受本次改造影响

### 文档同步

- `CLAUDE.md`：「角色清单」小节改写为「角色批量导入」（不再有随包示例文件）；「`mod_manager_config.json`」小节改写为「配置文件 `config/mod_manager_config.json`」，说明 `CONFIG_DIR`/`CONFIG_FILE`、运行时自动创建、`.gitignore` 仍生效；数据流与关键文件中的路径同步更新
- `README.md`：目录树移除 `chara_list.json`、新增 `config/` 节点；打包说明与配置说明同步更新
- `docs/framework.md`：目录树同步


---

## v2.5.0 — 依赖声明修复 + 完整迁移到 uv

**日期**: 2026-10-02

**背景**: 在评估「是否该改用 uv」时发现依赖声明本身是坏的：`pyproject.toml` 声明的构建后端不存在、漏声明 `PySide6-Fluent-Widgets`、多声明了从未被使用的 `Pillow`，且与 `requirements.txt` 早已不一致。因此先修复声明，再整体迁移到 uv（含 `uv.lock` 锁定与 `.venv` 环境），并把全部文档中的 conda 命令替换为 uv 命令。

### 修复 `pyproject.toml`（迁移前的必要修复）

| 问题 | 原内容 | 修正后 | 影响 |
|---|---|---|---|
| 构建后端不存在 | `build-backend = "setuptools.backends._legacy:_Backend"` | `setuptools.build_meta` | 原值实测报 `ModuleNotFoundError: No module named 'setuptools.backends'`，导致文档化的 `pip install -e .` 必然失败 |
| 漏声明运行时依赖 | `dependencies` 只有 PySide6 / Pillow / py7zr | 补 `PySide6-Fluent-Widgets>=1.11.0` | 代码中 8 个文件 `from qfluentwidgets import ...`，按原声明装出的环境无法启动 |
| 多余依赖 | `Pillow>=10.0.0` | 移除 | 全项目检索 `PIL` / `Pillow` 仅命中声明处，`src/` 与 `tests/` 从未 import；图片处理全部经由 Qt（`QPixmap` / `QIcon`） |
| 开发依赖无处声明 | 无 | 新增 `[dependency-groups].dev = ["pytest>=8.0", "pyinstaller>=6.0"]` | 采用 PEP 735 依赖组；二者此前均未在任何地方声明 |
| 包发现未显式声明 | 仅有 `package-dir = {"" = "src"}` | 补 `[tool.setuptools.packages.find] where = ["src"]` | 确保 `mod_manager` 包被正确发现与安装 |

### 迁移到 uv

- **新增 `uv.lock`**（约 616 KB，202 个包）—— 锁定全部依赖的精确版本，取代原先「只声明下限、无法复现」的状态；此文件**需要入库**
- **新增 `.python-version`**（`3.13`）—— 固定开发用 Python 版本，与 `requires-python = ">=3.10"` 的兼容性声明互补
- **新增 `[tool.uv] package = true`** —— 声明本项目自身也是要安装的包，因此 `uv sync` 会以可编辑模式把它装入 `.venv`
- **删除 `requirements.txt`** —— 它是「依赖声明分散且相互矛盾」的根源之一；现由 `pyproject.toml`（唯一声明来源）+ `uv.lock`（精确锁定）取代，需要传统格式时可用 `uv export --format requirements-txt` 导出
- **新增 `.venv/`**（该目录已由 `.gitignore` 第 17 行忽略）
- 环境实测版本：Python 3.13.11、PySide6 6.11.2、PySide6-Fluent-Widgets 1.11.3、py7zr 1.1.3、pytest 9.1.1、pyinstaller 6.22.3；**未安装 Pillow**，确认多余依赖已移除
- 工具安装方式：uv 0.12.22 通过 `pip install uv` 装入 conda base（`D:\MiniConda\Scripts\uv.exe`，该目录已在 PATH 中）；uv 会自动继承 pip 的清华镜像配置（`%APPDATA%\pip\pip.ini`）

### 文档命令替换

- `CLAUDE.md`：「环境」与「常用命令」两节整体重写为 uv 工作流（`uv sync` / `uv run ...`），并说明依赖声明的唯一来源。对应关系：`conda run -n Mod_Manager python X` → `uv run python X`
- `README.md`：「环境要求」重写，「从源码运行」「运行测试」「打包」全部改为 uv，新增「安装依赖」「依赖管理」两节；目录树以 `uv.lock` + `.python-version` 取代 `requirements.txt`
- `docs/framework.md`：「技术栈」表移除 Pillow 行、新增 py7zr 与 uv 行，并标注不依赖 Pillow 的原因；「开发环境」一节改为 uv；目录树同步
- `.vscode/settings.json`：默认环境管理器由 conda 改为 venv，并显式指向 `${workspaceFolder}\.venv\Scripts\python.exe`（该文件在 `.gitignore` 中，仅影响本地 IDE）

### 验证

- `uv lock` → Resolved 202 packages（2.30 s）；解释器选用 `D:\MiniConda\python.exe`（CPython 3.13.11）
- `uv sync` → 成功创建 `.venv`，`mod-manager==1.0.0` 以可编辑模式安装（证明修复后的构建后端生效），并生成 `mod-manager.exe` 入口脚本
- `uv run pytest tests/ -q` → **73 passed in 1.48s**
- `uv run python` 冒烟：PySide6 6.11.2 / qfluentwidgets 1.11.3 导入正常，`ModManagerWindow` 导入成功，`config_path()` 仍指向 `config/mod_manager_config.json` 且读到 3 个游戏配置
- 全项目检索确认：`src/`、`tests/` 无 `PIL` / `Pillow` 引用；除历史记录外无遗留的 conda 命令

### 遗留说明

- conda 环境 `Mod_Manager` **未删除**（属用户环境，删除不可逆）；迁移后已不需要，可自行执行 `conda env remove -n Mod_Manager`
- 本文件 v2.4.7 及更早条目中的 conda 命令属历史记录，按规范不回溯修改


---

## v2.5.1 — 修复换行符警告 + 修正 assets/ 的忽略配置

**日期**: 2026-10-02

**背景**: 提交时 git 输出大量 `LF will be replaced by CRLF the next time Git touches it` 警告，同时 `git add assets` 被 `.gitignore` 拒绝并提示 `The following paths are ignored`。经排查这是两个互不相关的问题。

### 问题一：换行符警告

**根因**：本机 **system 级**设置了 `core.autocrlf=true`（Git for Windows 的默认安装选项），而本仓库索引与工作区实际都是 LF。`autocrlf=true` 要求工作区为 CRLF，git 因此在每次触碰文件时提示"下次会把它换成 CRLF"。

三级配置查询结果：

| 层级 | `core.autocrlf` |
|---|---|
| local | 未设置 |
| global | 未设置 |
| **system** | **true** |

`git ls-files --eol` 当时显示索引全部为 `i/lf`，工作区多数为 `w/lf`，仅 `.idea/*` 与 `docs/version.md` 为 `w/crlf`；仓库内**没有** `.gitattributes`。

**修复**：新增 `.gitattributes`，以项目级声明统一换行符。仓库内的 `.gitattributes` 优先级高于 `core.autocrlf`，因此**无需修改任何全局或系统级 git 配置**。

- `* text=auto eol=lf` —— 文本文件在仓库与工作区统一为 LF
- `*.bat` / `*.cmd` 保持 `eol=crlf`（Windows 批处理需 CRLF 才能可靠执行）
- 显式声明 png / jpg / jpeg / ico / gif / bmp / webp / dds / buf / zip / 7z / rar / exe / dll / pyd 为 `binary`，避免被误判为文本而转换

**效果**：`git ls-files --eol` 确认所有文本文件已带上 `attr/text=auto eol=lf`、二进制为 `attr/-text`；`git status` **未**因此产生任何新的"已修改"条目（索引本就是 LF，无需 `git add --renormalize`）。

### 问题二：`assets/` 被忽略

**根因**：`.gitignore` 中同时存在忽略规则 `assets/` 与**已跟踪**的 `assets/favicon.ico`、`assets/icon.png`。忽略规则对已跟踪文件无效，所以这两者照常跟踪、其修改也照常被 `git add` 收录；但该规则会让 `assets/` 下**未来新增**的文件被静默忽略，且显式执行 `git add assets` 会直接报错 —— 属"半吊子"状态，最容易在添加新图标时出错。

**修复**：从 `.gitignore` 移除 `assets/` 行。理由：该目录现仅包含应用图标（窗口与打包图标 `favicon.ico`、母版 `icon.png`），二者都属仓库内容。同时更新该处注释，明确 `docs/` 与 `assets/` 均为仓库内容。`test/`、`tests/`、`resources/` 的忽略状态保持不变。

### 补充说明

- 两个问题**均非本次会话引入**：在 v2.5.0 之前执行 `git diff --stat` 时，未经我修改的 `src/mod_manager/main.py`、`editor_page.py`、`home_page.py` 已同样报出换行符警告
- 未修改任何全局或系统级 git 配置，也未执行 `git add --renormalize`
- 修复后工作区仍有 7 个文件为 CRLF（`.idea/` 下 5 个、`docs/version.md`、`src/mod_manager/ui/widgets/mod_viewer.py`）。它们在索引中仍是 LF，git 比较时会先清理行尾，因此**不会**被标记为已修改；下次检出时会随 `.gitattributes` 规范化为 LF，内容不受影响


---

## v2.5.2 — 应用图标更换为「蓝晶星环宝石徽章」+ 图标生成流程固化

**日期**: 2026-10-02

**背景**: 用户提供新图 `assets/蓝晶星环宝石徽章.png` 要求替换应用图标。此前两次换图标都由临时脚本处理，本次顺带把该流程固化为可复现的一步。

### 应用图标替换

- `assets/蓝晶星环宝石徽章.png`（1254×1254，RGBA，带透明通道）→ 重命名为 `assets/icon.png` 作为新母版；旧 `icon.png`（上次的 Gemini 生成图，1024×1024）移入回收站
- `assets/favicon.ico` 用新图重新生成：7 档尺寸（16/24/32/48/64/128/256），149,177 字节；旧文件移入回收站
- 与上一版的关键差异：**新图没有白色圆角底板，背景是透明的**。256px 下实测 53.9% 像素完全透明、43.3% 完全不透明，因此图标在浅色与深色任务栏上都不再是白底方块
- 生效范围不变：`ui/main_window.py:138` 的 `setWindowIcon(QIcon(window_icon_path()))` 与 `MOD Manager.spec` 的 `icon='assets/favicon.ico'` 共用同一文件，开发运行与打包产物同时更新

### 新增 `tools/make_icon.py`（图标生成流程固化）

- 由 `assets/icon.png`（母版）生成多尺寸 `assets/favicon.ico`，用法：`uv run python tools/make_icon.py`
- 生成 7 档尺寸并**校验结果**（缺少任一尺寸即返回非零退出码）；源图非正方形时给出警告；保留源图的透明通道
- 从此更换图标只需两步：覆盖 `assets/icon.png` → 运行该脚本，不再依赖临时脚本

### `Pillow` 重新加入依赖，但位于 dev 依赖组

- **修正 v2.5.0 的判断边界**：当时依据「`src/` 与 `tests/` 从未 import PIL」把 Pillow 判为多余依赖并移除，该结论对**运行期**依然成立；但图标生成这一构建期任务确实需要它 —— 移除后 `tools/make_icon.py` 立即以 `ModuleNotFoundError: No module named 'PIL'` 失败，证实了这一点
- 因此执行 `uv add --dev Pillow`，将其放入 `[dependency-groups].dev`：运行期依赖仍不含 Pillow，打包产物也不会带上它
- 实测版本 Pillow 12.3.0；`uv.lock` 由 202 个包更新为 203 个

### 文档同步

- `README.md`：新增「更换应用图标」一节（两步流程与生效范围）；目录树补 `tools/make_icon.py`
- `docs/framework.md`：目录树补 `tools/make_icon.py`
- `CLAUDE.md`：关键文件列表补 `tools/make_icon.py`，并说明 Pillow 位于 dev 依赖组的原因

### 验证

- `uv run python tools/make_icon.py` → 生成 149,177 字节的 ICO，含全部 7 档尺寸，脚本自校验通过
- Pillow 读回：`ICO sizes = [(16,16), (24,24), (32,32), (48,48), (64,64), (128,128), (256,256)]`
- Qt 实际加载：`ICON_IS_NULL = False`，`availableSizes()` 返回全部 7 档 —— 确认应用与资源管理器都能取到对应分辨率
- 透明通道确认：256px 下 53.9% 像素完全透明


---

## v2.5.3 — 修复快捷键解析的两处静默丢失（$active 过滤 + 组合键截断）

**日期**: 2026-10-02

**背景**: 用户反馈 `test/ZZ/待适配MOD` 下的两个 MOD 在界面上看不到 `.ini` 里定义的快捷键。排查后发现两个**互不相关**的解析缺陷，都会静默丢弃快捷键。

### 缺陷一：`condition = $active == 0` 的节被整体丢弃

`parse_shortcuts()` 中有一条 v2.3.0 引入的规则：

```python
if condition and re.search(r"\$active\d*\s*==\s*0", condition):
    continue
```

`待适配MOD` 的 3 个 ini 全部以 `condition = $active == 0` 约束换装快捷键，于是：

| MOD | ini 中 `key =` 行数 | 修复前解析出的条目 |
|---|---|---|
| `DISABLED AstraOffDayFull` | 9 | **1**（唯一没有 condition 的 `[KeySwapColor]`） |
| `DISABLED AstraShiningEriduFull` | 18 | **0** |

**`$active` 的真实语义**：它是 MOD 作者自定义的全局变量，3DMigoto 对它没有值约定。典型用法见 `Velina.ini`：

```ini
[Present]
    post $active = 0          ; 每帧先清零
[KeySwap0]
condition = $active == 1      ; 仅当该角色这一帧被渲染时才响应
[TextureOverrideVelinaLegsBlend]
    $active = 1               ; 渲染到该角色模型时置位
```

即"该 MOD 的角色这一帧是否出现在画面里"。而 `Astra.ini` / `AstraFES.ini` 中 `$active` 的**全部**出现是：`global $active` 声明、若干 `condition = $active == 0`、以及 `[Present]` 里的 `post $active = 0` —— **没有任何一处把它置为 1**，因此该条件**恒成立**，那些快捷键实际是"始终响应"的，完全有效。

**全局统计**（`test/` 下排除备份后的 29 个 ini）：

| 情况 | ini 数 |
|---|---|
| 只用 `$active == 1` | 26 |
| 只用 `$active == 0` | 3（全部位于 `待适配MOD`） |
| **同一文件中两者混用** | **0** |

最后一行是关键证据：若该规则本意是"过滤掉同一 MOD 内的备选/未激活绑定"，就必须存在混用的情况，而**一次都没有**。可见这条规则从未实现它声称的意图，只是在无差别地抹掉采用 `== 0` 写法的 MOD —— 它当初仅基于蕾米埃尔 / 维琳奈系列（全部使用 `== 1`）推断而来，属未被样本验证的猜测。

**修复**：移除该过滤，并在代码中写明原因，避免今后被重新加回。

### 缺陷二：组合键只保留第一个键

修复缺陷一后，`AstraFES.ini` 的 9 条快捷键全部显示为同一个 `Shift+r`，彼此无法区分。原因是 `_humanize_key()` 只取第一个非修饰 token（`elif not key:` 之后的分支永不执行）。

3DMigoto 官方文档（[Key (section)](https://leotorrez.github.io/modding/docs/key)）明确说明：

> **Key combinations** can be specified by separating key names with spaces, e.g. `"Shift Q"`. It is also possible to indicate that a key must _not_ be held for the binding to activate, e.g. `"NO_ALT F1"`.

即空格分隔的**每一个**非修饰 token 都属于该键。`shift no_ctrl r 1` 应译为 **Shift + R + 1**。全局统计中 `MOD MOD KEY KEY` 形状出现 18 次、`KEY KEY` 形状出现 16 次（如 `VK_RETURN VK_UP`），均受此缺陷影响。

**修复**：`_humanize_key()` 改为收集全部非修饰 token；`_human_to_raw()` 同步改为处理全部键 token —— 否则在快捷键面板里编辑这类组合键再写回 INI 时，会丢掉除最后一个以外的键。

### 修改文件

- `src/mod_manager/utils/ini_parser.py` — `parse_shortcuts()` 移除 `$active == 0` 过滤；`_humanize_key()` 与 `_human_to_raw()` 支持多键组合
- `tests/test_utils.py` — `test_skips_inactive_condition` 反转为 `test_keeps_binding_gated_on_active_zero`（该测试原本把上述错误假设固化成了断言）；新增 `test_multi_key_combination_keeps_every_key` 与 `test_multi_key_combination_round_trips`

### 验证

| MOD | 修复前 | 修复后 |
|---|---|---|
| `DISABLED AstraOffDayFull` | 1 条 | **9 条**：`SwapColor→Ctrl+9`、`SwapSweater→Ctrl+1` … `SwapRing→Ctrl+8` |
| `DISABLED AstraShiningEriduFull` | 0 条 | **18 条**：`AstraFES.ini` 的 `Shift+r+1`…`Shift+r+9` 与 `AstraSkin.ini` 的 `Shift+e+1`…`Shift+e+9`，标签依次为 Top / Ribbon / Skirt / Legs / Zipper / Glove / Underwear / Earrings / Choker |

- `uv run pytest tests/ -q` → **75 passed**（新增 2 项）
- **回归检查**（其余 MOD 不受影响）：`维琳奈` 79 条、`蕾米埃尔` 75 条，与修复前完全一致 —— 它们使用 `$active == 1`，原本就不触发该过滤规则
- `格莉丝` 解析结果为 0 条属**正常**：该目录为空（无子目录、无任何文件），并非解析问题
