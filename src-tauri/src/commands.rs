use std::fs;
use std::path::Path;
use std::process::Command;
use std::sync::Arc;

use base64::Engine;
use tauri::{AppHandle, Emitter, Manager, State};

use crate::archives::extract_single_archive_to_character;
use crate::config::ConfigService;
use crate::constants::GAMES;
use crate::filesystem::{
    child_dir, display_mod_name, find_preview_image, is_mod_disabled, parse_character_list,
    safe_listdir_dirs, toggle_in_dir, validate_folder_name,
};
use crate::ini_parser::{human_to_raw, parse_shortcuts, update_key_in_ini};
use crate::models::{
    AutoRefreshConfig, BatchOpResult, BootstrapPayload, CharacterInfo, GameInfo, ImportResult,
    ModEntry, ShortcutEntry, UiPrefs,
};
use crate::refresh::RefreshService;
use crate::thumbs::build_modimg_url;

pub struct AppState {
    pub config: Arc<ConfigService>,
    pub refresh: Arc<RefreshService>,
}

fn save_png(img: &image::DynamicImage, path: &Path) -> Result<(), String> {
    let stage = crate::filesystem::StagingDir::new(path.parent().ok_or("无法确定图片目录")?)?;
    let tmp = stage.0.join("new.png");
    img.save_with_format(&tmp, image::ImageFormat::Png)
        .map_err(|e| e.to_string())?;
    fs::rename(tmp, path).map_err(|e| format!("保存图片失败：{e}"))
}

fn scan_character_mods_summary(char_dir: &Path) -> (usize, usize) {
    let dirs = safe_listdir_dirs(char_dir);
    let total = dirs.len();
    let enabled = dirs.iter().filter(|n| !is_mod_disabled(n)).count();
    (total, enabled)
}

fn build_bootstrap(cfg_svc: &ConfigService) -> Result<BootstrapPayload, String> {
    let cfg = cfg_svc.checked_load()?;
    let active_game = cfg_svc.active_game(&cfg);
    let repo_folder = cfg.repo_folder.clone().unwrap_or_default();
    let auto_refresh = cfg_svc.auto_refresh(&cfg);
    let ui_prefs = cfg_svc.ui_prefs(&cfg);

    let games = GAMES
        .iter()
        .map(|meta| {
            let folder = cfg_svc.game_folder(&cfg, meta.name);
            let enabled = cfg_svc.is_game_enabled(&cfg, meta.name);
            let hidden = cfg_svc.hidden_characters(&cfg, meta.name);
            let character_count = if !folder.is_empty() && Path::new(&folder).is_dir() {
                safe_listdir_dirs(Path::new(&folder))
                    .into_iter()
                    .filter(|n| !hidden.contains(n))
                    .count()
            } else {
                0
            };
            GameInfo {
                name: meta.name.to_string(),
                icon_dir: meta.icon_dir.to_string(),
                accent: meta.accent.to_string(),
                folder,
                enabled,
                character_count,
            }
        })
        .collect();

    Ok(BootstrapPayload {
        games,
        active_game,
        repo_folder,
        auto_refresh,
        ui_prefs,
        base_dir: cfg_svc.base_dir().to_string_lossy().to_string(),
    })
}

fn list_mods_internal(char_dir: &Path) -> Vec<ModEntry> {
    if !char_dir.is_dir() {
        return Vec::new();
    }
    let mut mods: Vec<ModEntry> = safe_listdir_dirs(char_dir)
        .into_iter()
        .map(|folder_name| {
            let path = char_dir.join(&folder_name);
            let disabled = is_mod_disabled(&folder_name);
            let display_name = display_mod_name(&folder_name);
            let preview = find_preview_image(&path);
            let (preview_path, preview_url, preview_full_url, from_parent) = match preview {
                Some((p, fp)) => (
                    Some(p.to_string_lossy().to_string()),
                    Some(build_modimg_url(&p, Some(460))),
                    Some(build_modimg_url(&p, None)),
                    fp,
                ),
                None => (None, None, None, false),
            };
            ModEntry {
                folder_name,
                path: path.to_string_lossy().to_string(),
                display_name,
                disabled,
                preview_path,
                preview_url,
                preview_full_url,
                from_parent,
            }
        })
        .collect();

    mods.sort_by_key(|m| m.display_name.to_lowercase());
    mods
}

#[tauri::command]
pub async fn bootstrap(state: State<'_, AppState>) -> Result<BootstrapPayload, String> {
    let cfg = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || build_bootstrap(&cfg))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn get_characters(
    state: State<'_, AppState>,
    game: String,
    include_hidden: Option<bool>,
) -> Result<Vec<CharacterInfo>, String> {
    let cfg_svc = Arc::clone(&state.config);
    let show_hidden = include_hidden.unwrap_or(false);
    tokio::task::spawn_blocking(move || {
        let cfg = cfg_svc.load();
        let root_str = cfg_svc.game_folder(&cfg, &game);
        let root = Path::new(&root_str);
        if root_str.is_empty() || !root.is_dir() {
            return Vec::new();
        }
        let hidden_set = cfg_svc.hidden_characters(&cfg, &game);
        safe_listdir_dirs(root)
            .into_iter()
            .filter_map(|name| {
                let is_hidden = hidden_set.contains(&name);
                if !show_hidden && is_hidden {
                    return None;
                }
                let char_dir = root.join(&name);
                let icon_file = cfg_svc.character_icon_path(&name, &game);
                let (icon_path, icon_url) = if icon_file.is_file() {
                    (
                        Some(icon_file.to_string_lossy().to_string()),
                        Some(build_modimg_url(&icon_file, Some(128))),
                    )
                } else {
                    (None, None)
                };
                let (mod_count, enabled_count) = scan_character_mods_summary(&char_dir);
                Some(CharacterInfo {
                    name,
                    path: char_dir.to_string_lossy().to_string(),
                    icon_path,
                    icon_url,
                    mod_count,
                    enabled_count,
                    hidden: is_hidden,
                })
            })
            .collect()
    })
    .await
    .map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn get_mods(
    state: State<'_, AppState>,
    game: String,
    character: String,
) -> Result<Vec<ModEntry>, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let dir = cfg_svc.character_dir(&game, &character)?;
        Ok(list_mods_internal(&dir))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn toggle_mod(
    state: State<'_, AppState>,
    game: String,
    character: String,
    folder: String,
    exclusive: Option<bool>,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    let refresh = Arc::clone(&state.refresh);
    let is_exclusive = exclusive.unwrap_or(false);

    tokio::task::spawn_blocking(move || {
        let char_dir = cfg_svc.character_dir(&game, &character)?;
        toggle_in_dir(&char_dir, &folder, is_exclusive)?;
        refresh.request(&game);

        Ok(())
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn delete_mod(
    state: State<'_, AppState>,
    game: String,
    character: String,
    folder: String,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let char_dir = cfg_svc.character_dir(&game, &character)?;
        let target = child_dir(&char_dir, &folder)?;
        fs::remove_dir_all(&target).map_err(|e| format!("删除失败: {e}"))?;
        Ok(())
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn get_shortcuts(
    state: State<'_, AppState>,
    mod_path: String,
) -> Result<Vec<ShortcutEntry>, String> {
    state.config.check_mod_path(Path::new(&mod_path), false)?;
    tokio::task::spawn_blocking(move || parse_shortcuts(Path::new(&mod_path)))
        .await
        .map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn update_shortcut(
    state: State<'_, AppState>,
    raw_key: String,
    ini_path: String,
    section_index: i32,
    section_name: String,
    new_human_key: String,
) -> Result<(), String> {
    state.config.check_mod_path(Path::new(&ini_path), true)?;
    let trimmed = new_human_key.trim().to_string();
    if trimmed.is_empty() {
        return Err("快捷键不能为空".to_string());
    }
    tokio::task::spawn_blocking(move || {
        let new_raw = human_to_raw(&trimmed);
        update_key_in_ini(
            Path::new(&ini_path),
            section_index,
            &section_name,
            &raw_key,
            &new_raw,
        )
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn import_preview(
    state: State<'_, AppState>,
    game: String,
    character: String,
    folder: String,
    data_url: Option<String>,
    file_path: Option<String>,
) -> Result<ModEntry, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let char_dir = cfg_svc.character_dir(&game, &character)?;
        let mod_dir = child_dir(&char_dir, &folder)?;
        let raw_bytes = if let Some(durl) = data_url {
            let (_, payload) = durl
                .split_once(',')
                .ok_or_else(|| "图片数据格式不正确".to_string())?;
            base64::engine::general_purpose::STANDARD
                .decode(payload)
                .map_err(|e| format!("图片解码失败: {e}"))?
        } else if let Some(fp) = file_path {
            fs::read(&fp).map_err(|e| format!("读取图片失败: {e}"))?
        } else {
            return Err("未提供图片数据".to_string());
        };

        let img =
            image::load_from_memory(&raw_bytes).map_err(|e| format!("无法解析图片格式: {e}"))?;
        let dest = mod_dir.join("preview.png");
        save_png(&img, &dest)?;

        list_mods_internal(&char_dir)
            .into_iter()
            .find(|m| m.folder_name == folder)
            .ok_or_else(|| "保存后未找到 MOD".to_string())
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn import_archives(
    app: AppHandle,
    state: State<'_, AppState>,
    game: String,
    character: String,
    paths: Vec<String>,
) -> Result<BatchOpResult, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let char_dir = cfg_svc.character_dir(&game, &character)?;
        let total = paths.len();
        let mut succeeded = Vec::new();
        let mut failed = Vec::new();
        for (idx, p) in paths.into_iter().enumerate() {
            let name = Path::new(&p)
                .file_name()
                .and_then(|n| n.to_str())
                .unwrap_or("archive")
                .to_string();
            let _ = app.emit(
                "import:progress",
                serde_json::json!({ "current": idx + 1, "total": total, "name": name }),
            );
            match extract_single_archive_to_character(&char_dir, Path::new(&p)) {
                Ok(created_name) => succeeded.push(created_name),
                Err(err) => failed.push(err),
            }
        }
        Ok(BatchOpResult { succeeded, failed })
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn create_character(
    state: State<'_, AppState>,
    game: String,
    name: String,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let clean = validate_folder_name(&name)?;
        let target = cfg_svc.game_root(&game)?.join(&clean);
        if target.exists() {
            return Err("该角色文件夹已存在".to_string());
        }
        fs::create_dir_all(&target).map_err(|e| e.to_string())
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn rename_character(
    state: State<'_, AppState>,
    game: String,
    old_name: String,
    new_name: String,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let clean = validate_folder_name(&new_name)?;
        if clean == old_name {
            return Ok(());
        }
        let root = cfg_svc.game_root(&game)?;
        let old_path = child_dir(&root, &old_name)?;
        let new_path = root.join(&clean);
        if new_path.exists() {
            return Err("目标角色名已存在".to_string());
        }
        let old_icon = cfg_svc.character_icon_path(&old_name, &game);
        let new_icon = cfg_svc.character_icon_path(&clean, &game);
        let move_icon = old_icon.is_file() && !new_icon.exists();
        fs::rename(&old_path, &new_path).map_err(|e| e.to_string())?;
        if move_icon {
            if let Err(e) = fs::rename(&old_icon, &new_icon) {
                fs::rename(&new_path, &old_path)
                    .map_err(|err| format!("头像移动失败：{e}，目录回退失败：{err}"))?;
                return Err(e.to_string());
            }
        }
        let saved = cfg_svc.update(|c| {
            let key = if game == "鸣潮" { "鸣朝" } else { &game };
            if let Some(value) = c.character_states.remove(&format!("{key}:{old_name}")) {
                c.character_states.insert(format!("{key}:{clean}"), value);
            }
            if let Some(list) = c.hidden_characters.get_mut(&game) {
                for item in list.iter_mut() {
                    if item == &old_name {
                        *item = clean.clone();
                    }
                }
            }
        });
        if let Err(e) = saved {
            fs::rename(&new_path, &old_path)
                .map_err(|err| format!("配置保存失败：{e}，目录回退失败：{err}"))?;
            if move_icon {
                fs::rename(new_icon, old_icon).map_err(|err| format!("头像回退失败：{err}"))?;
            }
            return Err(e);
        }
        Ok(())
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn delete_character(
    state: State<'_, AppState>,
    game: String,
    name: String,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let target = cfg_svc.character_dir(&game, &name)?;
        fs::remove_dir_all(&target).map_err(|e| format!("删除失败: {e}"))?;
        cfg_svc
            .update(|c| {
                if let Some(list) = c.hidden_characters.get_mut(&game) {
                    list.retain(|n| n != &name);
                }
                let key = if game == "鸣潮" { "鸣朝" } else { &game };
                c.character_states.remove(&format!("{key}:{name}"));
            })
            .map(|_| ())
            .map_err(|e| format!("目录已删除，但配置清理失败：{e}"))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn import_characters_json(
    state: State<'_, AppState>,
    game: String,
    json_path: String,
) -> Result<ImportResult, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let root = cfg_svc.game_root(&game)?;
        let content = fs::read_to_string(&json_path).map_err(|e| e.to_string())?;
        let val: serde_json::Value =
            serde_json::from_str(&content).map_err(|e| format!("JSON 格式错误: {e}"))?;
        let names = parse_character_list(&val);
        if names.is_empty() {
            return Err(r#"JSON 中未找到角色列表，支持根数组或 {"characters": [...]}"#.to_string());
        }
        let mut created = 0usize;
        let mut errors = Vec::new();
        for n in &names {
            match validate_folder_name(n) {
                Ok(clean) => {
                    let dir = root.join(&clean);
                    if !dir.is_dir() {
                        if fs::create_dir_all(&dir).is_ok() {
                            created += 1;
                        } else {
                            errors.push(n.clone());
                        }
                    }
                }
                Err(_) => errors.push(n.clone()),
            }
        }
        Ok(ImportResult {
            total: names.len(),
            created,
            errors,
        })
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn import_character_avatar(
    state: State<'_, AppState>,
    game: String,
    name: String,
    image_path: String,
) -> Result<(), String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        cfg_svc.character_dir(&game, &name)?;
        let bytes = fs::read(&image_path).map_err(|e| format!("读取头像失败: {e}"))?;
        let img = image::load_from_memory(&bytes).map_err(|e| format!("无法解析图片: {e}"))?;
        let dest = cfg_svc.character_icon_path(&name, &game);
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        save_png(&img, &dest)
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn toggle_character_hidden(
    state: State<'_, AppState>,
    game: String,
    name: String,
    hidden: bool,
) -> Result<(), String> {
    state.config.update(|cfg| {
        let entry = cfg.hidden_characters.entry(game).or_default();
        if hidden {
            if !entry.contains(&name) {
                entry.push(name);
                entry.sort();
            }
        } else {
            entry.retain(|x| x != &name);
        }
    })?;
    Ok(())
}

#[tauri::command]
pub async fn set_active_game(state: State<'_, AppState>, game: String) -> Result<(), String> {
    state.config.update(|cfg| {
        cfg.active_game = Some(game);
    })?;
    Ok(())
}

#[tauri::command]
pub async fn set_game_folder(
    state: State<'_, AppState>,
    game: String,
    folder: String,
) -> Result<(), String> {
    state.config.update(|cfg| {
        if folder.trim().is_empty() {
            cfg.games.remove(&game);
        } else {
            cfg.games.insert(game, folder);
        }
    })?;
    Ok(())
}

#[tauri::command]
pub async fn set_game_enabled(
    state: State<'_, AppState>,
    game: String,
    enabled: bool,
) -> Result<(), String> {
    let cfg = state.config.checked_load()?;
    if !enabled
        && !GAMES
            .iter()
            .any(|g| g.name != game && state.config.is_game_enabled(&cfg, g.name))
    {
        return Err("请至少保留一个启用的游戏".into());
    }
    state.config.update(|cfg| {
        cfg.game_enabled.insert(game, enabled);
    })?;
    Ok(())
}

#[tauri::command]
pub async fn set_repo_folder(state: State<'_, AppState>, folder: String) -> Result<(), String> {
    state.config.update(|cfg| {
        cfg.repo_folder = Some(folder);
    })?;
    Ok(())
}

#[tauri::command]
pub async fn set_auto_refresh(
    state: State<'_, AppState>,
    config: AutoRefreshConfig,
) -> Result<(), String> {
    state.config.set_auto_refresh_fields(config.clone())?;
    state.refresh.configure(&config);
    Ok(())
}

#[tauri::command]
pub async fn set_ui_prefs(state: State<'_, AppState>, prefs: UiPrefs) -> Result<(), String> {
    state.config.update(|cfg| {
        cfg.ui_prefs = Some(prefs);
    })?;
    Ok(())
}

#[tauri::command]
pub async fn trigger_refresh_now(state: State<'_, AppState>, game: String) -> Result<(), String> {
    let refresh = Arc::clone(&state.refresh);
    tokio::task::spawn_blocking(move || refresh.trigger_manual(&game))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn open_folder(path: String) -> Result<(), String> {
    let target = Path::new(&path);
    if !target.is_absolute() || !target.is_dir() {
        return Err("目录不存在".to_string());
    }
    #[cfg(windows)]
    {
        Command::new("explorer")
            .arg(target)
            .spawn()
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
pub async fn reveal_in_explorer(path: String) -> Result<(), String> {
    let target = Path::new(&path);
    if !target.exists() {
        return Err("路径不存在".to_string());
    }
    #[cfg(windows)]
    {
        Command::new("explorer")
            .arg(format!("/select,{}", target.display()))
            .spawn()
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

#[tauri::command]
pub async fn set_always_on_top(app: AppHandle, on_top: bool) -> Result<(), String> {
    let win = app
        .get_webview_window("main")
        .ok_or_else(|| "找不到主窗口".to_string())?;
    win.set_always_on_top(on_top).map_err(|e| e.to_string())
}
