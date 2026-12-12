use std::fs;
use std::path::{Path, PathBuf};

use crate::constants::DISABLED_PREFIX;

const INVALID_CHARS: &[char] = &['<', '>', ':', '"', '/', '\\', '|', '?', '*'];
const WIN_RESERVED: &[&str] = &[
    "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8",
    "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
];

pub fn is_mod_disabled(folder_name: &str) -> bool {
    folder_name.starts_with(DISABLED_PREFIX)
}

pub fn display_mod_name(folder_name: &str) -> String {
    folder_name
        .strip_prefix(DISABLED_PREFIX)
        .unwrap_or(folder_name)
        .to_string()
}

pub fn toggle_mod_name(folder_name: &str) -> String {
    if let Some(rest) = folder_name.strip_prefix(DISABLED_PREFIX) {
        rest.to_string()
    } else {
        format!("{DISABLED_PREFIX}{folder_name}")
    }
}

pub fn safe_listdir_dirs(root: &Path) -> Vec<String> {
    let Ok(entries) = fs::read_dir(root) else {
        return Vec::new();
    };
    let mut names: Vec<String> = entries
        .filter_map(|e| e.ok())
        .filter(|e| e.file_type().is_ok_and(|t| t.is_dir()) && !is_link(&e.path()))
        .filter(|e| !e.file_name().to_string_lossy().starts_with(".mm-stage-"))
        .filter_map(|e| e.file_name().into_string().ok())
        .collect();
    names.sort_by_key(|a| a.to_lowercase());
    names
}

/// Only `preview.png` is recognized; falls back to parent directory if missing in mod folder.
pub fn find_preview_image(mod_folder: &Path) -> Option<(PathBuf, bool)> {
    let direct = mod_folder.join("preview.png");
    if direct.is_file() {
        return Some((direct, false));
    }
    if let Some(parent) = mod_folder.parent() {
        let fallback = parent.join("preview.png");
        if fallback.is_file() {
            return Some((fallback, true));
        }
    }
    None
}

pub fn validate_folder_name(name: &str) -> Result<String, String> {
    let trimmed = name.trim();
    if trimmed.is_empty() {
        return Err("名称不能为空".to_string());
    }
    let stem = trimmed
        .split('.')
        .next()
        .unwrap_or_default()
        .trim_end()
        .to_ascii_uppercase();
    if trimmed.ends_with('.')
        || WIN_RESERVED.contains(&stem.as_str())
        || trimmed.chars().any(char::is_control)
    {
        return Err("不能使用 Windows 保留名、控制字符或以点结尾的名称".into());
    }
    if trimmed.chars().any(|c| INVALID_CHARS.contains(&c)) {
        return Err(r#"名称不能包含 \ / : * ? " < > |"#.to_string());
    }
    Ok(trimmed.to_string())
}

pub fn sanitize_folder_name(name: &str) -> String {
    let cleaned: String = name
        .chars()
        .filter(|c| !INVALID_CHARS.contains(c))
        .collect();
    let trimmed = cleaned.trim_matches(|c| c == ' ' || c == '.');
    let mut out = if trimmed.is_empty() {
        "MOD".to_string()
    } else {
        trimmed.to_string()
    };
    if WIN_RESERVED.contains(&out.to_uppercase().as_str()) {
        out = format!("_{out}");
    }
    out
}

pub fn parse_character_list(val: &serde_json::Value) -> Vec<String> {
    match val {
        serde_json::Value::Array(arr) => arr
            .iter()
            .filter_map(|v| match v {
                serde_json::Value::String(s) => {
                    let t = s.trim();
                    if t.is_empty() {
                        None
                    } else {
                        Some(t.to_string())
                    }
                }
                serde_json::Value::Number(n) => Some(n.to_string()),
                _ => None,
            })
            .collect(),
        serde_json::Value::Object(map) => map
            .get("characters")
            .map(parse_character_list)
            .unwrap_or_default(),
        _ => Vec::new(),
    }
}

pub fn is_link(path: &Path) -> bool {
    let Ok(meta) = fs::symlink_metadata(path) else {
        return true;
    };
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if meta.file_attributes() & 0x400 != 0 {
            return true;
        }
    }
    meta.is_symlink()
}

pub fn is_inside(path: &Path, root: &Path) -> bool {
    if !root.is_absolute() {
        return false;
    }
    match (path.canonicalize(), root.canonicalize()) {
        (Ok(p), Ok(r)) => p != r && p.starts_with(r),
        _ => false,
    }
}

pub fn is_child(path: &Path, root: &Path) -> bool {
    root.is_absolute() && !is_link(path) && path.parent() == Some(root) && is_inside(path, root)
}

pub fn child_dir(root: &Path, name: &str) -> Result<PathBuf, String> {
    let path = root.join(name);
    if validate_folder_name(name)? != name || !is_child(&path, root) || !path.is_dir() {
        return Err(format!("目录无效或已移动：{name}"));
    }
    Ok(path)
}

pub struct StagingDir(pub PathBuf);
impl StagingDir {
    pub fn new(parent: &Path) -> Result<Self, String> {
        let path = parent.join(format!(".mm-stage-{:016x}", fastrand::u64(..)));
        fs::create_dir(&path).map_err(|e| e.to_string())?;
        Ok(Self(path))
    }
}
impl Drop for StagingDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub fn atomic_write(path: &Path, bytes: &[u8]) -> Result<(), String> {
    let stage = StagingDir::new(path.parent().ok_or("文件目录无效")?)?;
    let tmp = stage.0.join("new");
    fs::write(&tmp, bytes).map_err(|e| e.to_string())?;
    fs::rename(tmp, path).map_err(|e| format!("无法保存 {}：{e}", path.display()))
}

pub fn toggle_in_dir(dir: &Path, folder: &str, exclusive: bool) -> Result<(), String> {
    child_dir(dir, folder)?;
    let names = if exclusive {
        safe_listdir_dirs(dir)
    } else {
        vec![folder.to_owned()]
    };
    let mut plan = Vec::new();
    for name in names {
        if exclusive && (name == folder) != is_mod_disabled(&name) {
            continue;
        }
        let new_name = toggle_mod_name(&name);
        if validate_folder_name(&new_name)? != new_name
            || is_mod_disabled(&new_name) == is_mod_disabled(&name)
        {
            return Err(format!("无效的模组名称：{name}"));
        }
        let target = dir.join(&new_name);
        if target.try_exists().map_err(|e| e.to_string())? {
            return Err(format!("同名目录已存在：{new_name}"));
        }
        plan.push((child_dir(dir, &name)?, target));
    }
    for (i, (from, to)) in plan.iter().enumerate() {
        if let Err(e) = fs::rename(from, to) {
            let mut errors = vec![e.to_string()];
            for (old, new) in plan[..i].iter().rev() {
                if let Err(err) = fs::rename(new, old) {
                    errors.push(format!("无法还原 {}：{err}", old.display()));
                }
            }
            return Err(errors.join("；"));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs::File;

    #[test]
    fn test_disabled_prefix_helpers() {
        assert!(!is_mod_disabled("SkinA"));
        assert!(is_mod_disabled("DISABLED SkinA"));
        assert_eq!(display_mod_name("DISABLED SkinA"), "SkinA");
        assert_eq!(toggle_mod_name("SkinA"), "DISABLED SkinA");
        assert_eq!(toggle_mod_name("DISABLED SkinA"), "SkinA");
    }

    #[test]
    fn test_find_preview_image_priority_and_fallback() {
        let tmp = std::env::temp_dir().join(format!("mm_test_prev_{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let mod_dir = tmp.join("mod_a");
        fs::create_dir_all(&mod_dir).unwrap();

        assert!(find_preview_image(&mod_dir).is_none());

        // Ignores non-preview.png
        File::create(mod_dir.join("screenshot.png")).unwrap();
        assert!(find_preview_image(&mod_dir).is_none());

        // Falls back to parent preview.png
        let parent_prev = tmp.join("preview.png");
        File::create(&parent_prev).unwrap();
        let found = find_preview_image(&mod_dir).unwrap();
        assert_eq!(found, (parent_prev, true));

        // Mod folder preview.png wins
        let mod_prev = mod_dir.join("preview.png");
        File::create(&mod_prev).unwrap();
        let found2 = find_preview_image(&mod_dir).unwrap();
        assert_eq!(found2, (mod_prev, false));

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn test_parse_character_list() {
        let arr = serde_json::json!(["  Alice ", "", "Bob"]);
        assert_eq!(parse_character_list(&arr), vec!["Alice", "Bob"]);
        let obj = serde_json::json!({"characters": ["Changli", "Jinhsi"]});
        assert_eq!(parse_character_list(&obj), vec!["Changli", "Jinhsi"]);
        assert!(parse_character_list(&serde_json::json!(123)).is_empty());
    }
}
