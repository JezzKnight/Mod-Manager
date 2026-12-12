use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GameInfo {
    pub name: String,
    pub icon_dir: String,
    pub accent: String,
    pub folder: String,
    pub enabled: bool,
    pub character_count: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CharacterInfo {
    pub name: String,
    pub path: String,
    pub icon_path: Option<String>,
    pub icon_url: Option<String>,
    pub mod_count: usize,
    pub enabled_count: usize,
    pub hidden: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ModEntry {
    pub folder_name: String,
    pub path: String,
    pub display_name: String,
    pub disabled: bool,
    pub preview_path: Option<String>,
    pub preview_url: Option<String>,
    pub preview_full_url: Option<String>,
    pub from_parent: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ShortcutEntry {
    pub label: String,
    pub key: String,
    pub ini_path: String,
    pub section_index: i32,
    pub section_name: String,
    pub raw_key: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutoRefreshConfig {
    pub enabled: bool,
    pub on_focus: bool,
    pub immediate: bool,
    pub hotkey_vk: u16,
}

impl Default for AutoRefreshConfig {
    fn default() -> Self {
        Self {
            enabled: true,
            on_focus: true,
            immediate: false,
            hotkey_vk: crate::constants::DEFAULT_REFRESH_VK,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
#[serde(default)]
pub struct UiPrefs {
    pub theme: String,       // "dark" | "light"
    pub layout: String,      // "grid" | "list"
    pub card_aspect: String, // "portrait" | "square" | "landscape"
}

impl Default for UiPrefs {
    fn default() -> Self {
        Self {
            theme: "dark".to_string(),
            layout: "grid".to_string(),
            card_aspect: "portrait".to_string(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BootstrapPayload {
    pub games: Vec<GameInfo>,
    pub active_game: String,
    pub repo_folder: String,
    pub auto_refresh: AutoRefreshConfig,
    pub ui_prefs: UiPrefs,
    pub base_dir: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ImportResult {
    pub total: usize,
    pub created: usize,
    pub errors: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BatchOpResult {
    pub succeeded: Vec<String>,
    pub failed: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RepoItem {
    pub name: String,
    pub path: String,
    pub is_dir: bool,
    pub is_archive: bool,
    pub size: u64,
    pub modified_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct AppConfigFile {
    #[serde(default)]
    pub main_folder: Option<String>,
    #[serde(default)]
    pub active_game: Option<String>,
    #[serde(default)]
    pub games: HashMap<String, String>,
    #[serde(default)]
    pub hidden_characters: HashMap<String, Vec<String>>,
    #[serde(default)]
    pub repo_folder: Option<String>,
    #[serde(default)]
    pub game_enabled: HashMap<String, bool>,
    #[serde(default)]
    pub character_states: HashMap<String, serde_json::Value>,
    #[serde(default)]
    pub auto_refresh: Option<RawAutoRefresh>,
    #[serde(default)]
    pub ui_prefs: Option<UiPrefs>,
    #[serde(flatten)]
    pub extra: HashMap<String, serde_json::Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct RawAutoRefresh {
    pub enabled: Option<bool>,
    pub on_focus: Option<bool>,
    pub immediate: Option<bool>,
    pub hotkey_vk: Option<u16>,
}
