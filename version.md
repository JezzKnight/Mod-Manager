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
