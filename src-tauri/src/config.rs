use crate::filesystem::{atomic_write, child_dir, is_child, is_inside};
use std::collections::{HashMap, HashSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use crate::constants::{find_game, CONFIG_DIR, CONFIG_FILE, DEFAULT_REFRESH_VK, GAMES};
use crate::models::{AppConfigFile, AutoRefreshConfig, RawAutoRefresh, UiPrefs};

pub struct ConfigService {
    base_dir: PathBuf,
    lock: Mutex<()>,
}

impl ConfigService {
    pub fn new(base_dir: PathBuf) -> Self {
        let svc = Self {
            base_dir,
            lock: Mutex::new(()),
        };
        svc.ensure_app_directories();
        svc
    }

    pub fn base_dir(&self) -> &Path {
        &self.base_dir
    }

    pub fn config_dir(&self) -> PathBuf {
        self.base_dir.join(CONFIG_DIR)
    }

    pub fn config_path(&self) -> PathBuf {
        let dir = self.config_dir();
        let _ = fs::create_dir_all(&dir);
        dir.join(CONFIG_FILE)
    }

    pub fn resources_dir(&self) -> PathBuf {
        self.base_dir.join("resources")
    }

    pub fn character_icon_dir(&self) -> PathBuf {
        self.resources_dir().join("icons")
    }

    pub fn character_icon_path(&self, character_name: &str, game_name: &str) -> PathBuf {
        if let Some(meta) = find_game(game_name) {
            self.character_icon_dir()
                .join(meta.icon_dir)
                .join(format!("{character_name}.png"))
        } else {
            self.character_icon_dir()
                .join(format!("{character_name}.png"))
        }
    }

    pub fn ensure_app_directories(&self) {
        let _ = fs::create_dir_all(self.config_dir());
        let _ = fs::create_dir_all(self.character_icon_dir());
        for g in GAMES {
            let _ = fs::create_dir_all(self.character_icon_dir().join(g.icon_dir));
        }
    }

    pub fn load(&self) -> AppConfigFile {
        self.checked_load().unwrap_or_default()
    }
    pub fn checked_load(&self) -> Result<AppConfigFile, String> {
        let _guard = self.lock.lock().unwrap();
        self.load_unlocked()
    }

    fn load_unlocked(&self) -> Result<AppConfigFile, String> {
        let path = self.config_path();
        let content = match fs::read_to_string(&path) {
            Ok(s) => s,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                return Ok(AppConfigFile::default())
            }
            Err(e) => return Err(format!("无法读取 {}：{e}", path.display())),
        };
        let mut cfg: AppConfigFile =
            serde_json::from_str(content.trim_start_matches('\u{feff}'))
                .map_err(|e| format!("配置文件格式错误，请检查 {}。{e}", path.display()))?;
        // Python builds used 鸣朝. Preserve that key on disk for users sharing the config.
        fn normalize<T>(map: &mut HashMap<String, T>) {
            if let Some(value) = map.remove("鸣朝") {
                map.entry("鸣潮".into()).or_insert(value);
            }
        }
        normalize(&mut cfg.games);
        normalize(&mut cfg.game_enabled);
        normalize(&mut cfg.hidden_characters);
        if cfg.active_game.as_deref() == Some("鸣朝") {
            cfg.active_game = Some("鸣潮".into());
        }
        Ok(cfg)
    }

    pub fn game_root(&self, game: &str) -> Result<PathBuf, String> {
        let cfg = self.checked_load()?;
        let path = PathBuf::from(self.game_folder(&cfg, game));
        if find_game(game).is_none() || !path.is_absolute() || !path.is_dir() {
            return Err(format!("请在设置中选择「{game}」的模组主目录"));
        }
        Ok(path)
    }

    pub fn character_dir(&self, game: &str, name: &str) -> Result<PathBuf, String> {
        child_dir(&self.game_root(game)?, name)
    }

    pub fn is_character_dir(&self, path: &Path) -> bool {
        let cfg = self.load();
        path.is_dir()
            && GAMES
                .iter()
                .any(|g| is_child(path, Path::new(&self.game_folder(&cfg, g.name))))
    }

    pub fn check_mod_path(&self, path: &Path, ini: bool) -> Result<(), String> {
        let cfg = self.checked_load()?;
        for g in GAMES {
            let Some(root) = cfg.games.get(g.name).map(Path::new) else {
                continue;
            };
            let Ok(rel) = path.strip_prefix(root) else {
                continue;
            };
            if !is_inside(path, root)
                || rel
                    .components()
                    .any(|c| !matches!(c, std::path::Component::Normal(_)))
            {
                continue;
            }
            let mut parts = rel.iter();
            let (Some(c), Some(m)) = (parts.next(), parts.next()) else {
                continue;
            };
            let character = child_dir(root, c.to_str().ok_or("角色名称无效")?)?;
            let folder = child_dir(&character, m.to_str().ok_or("模组名称无效")?)?;
            if (!ini && path == folder)
                || (ini
                    && path.is_file()
                    && is_inside(path, &folder)
                    && path
                        .extension()
                        .is_some_and(|ext| ext.eq_ignore_ascii_case("ini")))
            {
                return Ok(());
            }
        }
        Err("请选择已配置游戏中的模组或 INI 文件".into())
    }

    fn save_unlocked(&self, cfg: &AppConfigFile) -> Result<(), String> {
        let path = self.config_path();
        let mut cfg = cfg.clone();
        fn legacy<T>(map: &mut HashMap<String, T>) {
            if let Some(v) = map.remove("鸣潮") {
                map.insert("鸣朝".into(), v);
            } else {
                map.remove("鸣朝");
            }
        }
        legacy(&mut cfg.games);
        legacy(&mut cfg.game_enabled);
        legacy(&mut cfg.hidden_characters);
        if cfg.active_game.as_deref() == Some("鸣潮") {
            cfg.active_game = Some("鸣朝".into());
        }
        let json = serde_json::to_string_pretty(&cfg).map_err(|e| e.to_string())?;
        atomic_write(&path, json.as_bytes())
    }

    pub fn update<F>(&self, f: F) -> Result<AppConfigFile, String>
    where
        F: FnOnce(&mut AppConfigFile),
    {
        let _guard = self.lock.lock().unwrap();
        let mut cfg = self.load_unlocked()?;
        f(&mut cfg);
        self.save_unlocked(&cfg)?;
        Ok(cfg)
    }

    pub fn active_game(&self, cfg: &AppConfigFile) -> String {
        if let Some(active) = &cfg.active_game {
            if find_game(active).is_some() && self.is_game_enabled(cfg, active) {
                return active.clone();
            }
        }
        GAMES
            .iter()
            .find(|g| self.is_game_enabled(cfg, g.name))
            .map(|g| g.name.to_string())
            .unwrap_or_default()
    }

    pub fn is_game_enabled(&self, cfg: &AppConfigFile, game_name: &str) -> bool {
        cfg.game_enabled.get(game_name).copied().unwrap_or_else(|| {
            matches!(game_name, "终末地" | "鸣潮" | "绝区零") || cfg.games.contains_key(game_name)
        })
    }

    pub fn game_folder(&self, cfg: &AppConfigFile, game_name: &str) -> String {
        cfg.games.get(game_name).cloned().unwrap_or_default()
    }

    pub fn hidden_characters(&self, cfg: &AppConfigFile, game_name: &str) -> HashSet<String> {
        cfg.hidden_characters
            .get(game_name)
            .map(|v| v.iter().cloned().collect())
            .unwrap_or_default()
    }

    pub fn auto_refresh(&self, cfg: &AppConfigFile) -> AutoRefreshConfig {
        let raw = cfg.auto_refresh.as_ref();
        let vk = raw
            .and_then(|r| r.hotkey_vk)
            .filter(|&v| v > 0 && v < 256)
            .unwrap_or(DEFAULT_REFRESH_VK);
        AutoRefreshConfig {
            enabled: raw.and_then(|r| r.enabled).unwrap_or(true),
            on_focus: raw.and_then(|r| r.on_focus).unwrap_or(true),
            immediate: raw.and_then(|r| r.immediate).unwrap_or(false),
            hotkey_vk: vk,
        }
    }

    pub fn ui_prefs(&self, cfg: &AppConfigFile) -> UiPrefs {
        cfg.ui_prefs.clone().unwrap_or_default()
    }

    pub fn allowed_roots(&self) -> Vec<PathBuf> {
        let cfg = self.load();
        let mut roots: Vec<PathBuf> = cfg
            .games
            .values()
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .collect();
        roots.push(self.resources_dir());
        roots
    }

    pub fn set_auto_refresh_fields(&self, next: AutoRefreshConfig) -> Result<(), String> {
        self.update(|cfg| {
            cfg.auto_refresh = Some(RawAutoRefresh {
                enabled: Some(next.enabled),
                on_focus: Some(next.on_focus),
                immediate: Some(next.immediate),
                hotkey_vk: Some(next.hotkey_vk),
            });
        })
        .map(|_| ())
    }
}

/// Resolve base_dir: in dev mode, locate repo root (`config/` or `resources/`),
/// in release mode use the executable's directory (or fallback to current dir).
pub fn resolve_base_dir() -> PathBuf {
    if cfg!(debug_assertions) {
        let manifest_parent = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .map(|p| p.to_path_buf());
        if let Some(root) = manifest_parent {
            if root.join("config").exists() || root.join("resources").exists() {
                return root;
            }
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            return dir.to_path_buf();
        }
    }
    std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}
