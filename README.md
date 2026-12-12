# MOD Manager

Windows 桌面模组管理器。默认启用**终末地、鸣潮、绝区零**。可以在设置中单独开启旧版支持的原神和崩坏：星穹铁道。

## 使用

1. 打开 `MOD Manager.exe`。选择左上角的游戏，在设置中为它选择模组主目录。例如下方的 `Mods`。
2. 主目录下每个子目录代表一个角色。也可以从「角色」新建目录，或从 JSON 数组、含 `characters` 数组的对象批量创建。
3. 在模组库中选择角色，点击「导入模组」或拖入 ZIP、7Z、RAR 文件。单个顶层文件夹会直接成为模组，多文件压缩包按包名建立目录。已存在的同名文件夹会保留，原压缩包不会删除。

```text
Mods/
└── 角色名/
    ├── 外观 A/
    │   ├── preview.png
    │   └── main.ini
    └── DISABLED 外观 B/
        └── main.ini
```

- 点击图片、名称或开关可单独启停。应用给目录名添加或去掉 `DISABLED ` 前缀，末尾有一个空格。右键菜单中的「仅启用此项」会禁用同角色的其他模组。
- 右键或点击卡片菜单可查看原图、设置预览、打开模组文件夹和编辑快捷键。预览优先使用模组中的 `preview.png`，缺少时使用角色目录中的同名文件。
- `Ctrl+K` 打开命令面板，`Ctrl+F` 或 `/` 搜索当前角色的模组，`F5` 重新扫描模组库。
- 仓库可以多选、解压、移动和删除项目。移动压缩包会移动压缩包本身。要安装到角色目录，请从模组库导入，或先在仓库解压再移动文件夹。
- 默认在切回对应游戏时发送重载键。请将设置中的重载键与 3DMigoto 的 `reload_config` 保持一致。默认值是 F10。
- **删除会永久移除文件。** 角色、模组和仓库项目在删除前都需要确认。

## Windows 运行与升级

运行需要 Microsoft Edge WebView2 Runtime。ZIP 和 7Z 由 Rust 处理。RAR 需要安装 UnRAR、WinRAR 或 7-Zip，程序会查找 PATH 和标准安装目录。

发行版从可执行文件所在目录读取 `config/mod_manager_config.json` 和 `resources/icons/`，请使用可写目录。旧版用户可以把新版 EXE 放入原目录，或将这两个目录复制到新 EXE 旁。建议先备份配置，避免两个版本同时写入。旧版持久化键「鸣朝」仍可读取，界面统一显示「鸣潮」。保留角色隐藏设置、目录、旧版浏览状态和顶层扩展字段。新版提供网格和列表，旧版轮播偏好保留在文件中。

头像按 `resources/icons/<游戏代号>/<角色文件夹名>.png` 存放。终末地、鸣潮、绝区零分别使用 `ZMD`、`MC`、`ZZZ`。头像属于本地资源，干净检出时可在角色页添加，缺失时显示首字。

## 开发与构建

在项目根目录运行。开发环境需要 Node.js、npm、Rust MSVC 工具链、Visual Studio C++ 生成工具和 Windows SDK。本机验证使用 Node.js 24。

```powershell
npm ci
npm run desktop
```

| 命令 | 用途 |
| --- | --- |
| `npm run desktop` | 启动 Tauri 开发窗口，使用项目根目录的真实配置 |
| `npm run dev` | Vite 浏览器预览，使用内存示例数据和可用的本地头像 |
| `npm run build` | 类型检查并构建生产前端到 `dist/ui` |
| `npm run portable` | 构建 Release EXE 并将可用头像复制到 `dist/portable`，不复制配置，不覆盖已有头像 |
| `npm test` | 使用本机 Edge 运行 Playwright 交互测试 |
| `npm run format` | 格式化前端及交互测试 |

```powershell
cargo test --locked --manifest-path src-tauri/Cargo.toml
cargo clippy --locked --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings
# 使用已安装的 WinRAR 测试真实 RAR 文件
cargo test --locked --manifest-path src-tauri/Cargo.toml --lib -- --include-ignored
# 先构建便携版，再使用临时文件夹验证 WebView2、缩略图和模组开关
./tools/smoke-desktop.ps1
```

## 代码结构

- `frontend/App.tsx` 管理窗口、导航、设置和原生事件。`useLibrary.ts` 负责角色选择、扫描和写操作。`api.ts` 与 `types.ts` 描述前后端契约。
- `frontend/components/` 存放角色侧栏、模组卡片、确认框、快捷键抽屉和全局命令面板。`pages/` 包含模组库、角色、仓库和设置。
- `src-tauri/src/lib.rs` 注册命令、图片协议和重载轮询。`commands.rs` 与 `repository.rs` 分别承接模组管理和仓库操作。
- `config.rs` 处理旧配置与原子替换。`filesystem.rs` 负责路径边界、命名、目录切换与回退。`archives.rs` 在同一磁盘暂存解压结果，完成后再移入目标。
- `ini_parser.rs` 按需读取按键，写入前核对原值。`thumbs.rs` 通过异步协议提供受目录范围限制的图片。`refresh.rs` 与 `winapi.rs` 处理各游戏独立的重载请求。

项目变更见 [更新记录](docs/version.md)。
