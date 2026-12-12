use std::collections::{HashMap, HashSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use regex::Regex;
use walkdir::WalkDir;

use crate::models::ShortcutEntry;

fn key_swap_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^\[KeySwap_?(\d+)\]$").unwrap())
}

fn generic_key_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^\[key([^\]]*)\]").unwrap())
}

fn key_line_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^key\s*=\s*(.+)$").unwrap())
}

fn var_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^\$(\w+)\s*=").unwrap())
}

fn backup_file_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^(?:DISABLED[_.\- ]|BACKUP[_.\- ])").unwrap())
}

fn key_map() -> &'static HashMap<String, String> {
    static MAP: OnceLock<HashMap<String, String>> = OnceLock::new();
    MAP.get_or_init(|| {
        let mut m = HashMap::new();
        let pairs = [
            ("vk_lbutton", "Mouse Left"),
            ("vk_rbutton", "Mouse Right"),
            ("vk_mbutton", "Mouse Middle"),
            ("vk_up", "↑"),
            ("vk_down", "↓"),
            ("vk_left", "←"),
            ("vk_right", "→"),
            ("vk_space", "Space"),
            ("vk_return", "Enter"),
            ("vk_tab", "Tab"),
            ("vk_escape", "Esc"),
            ("vk_back", "Backspace"),
            ("vk_delete", "Del"),
            ("vk_insert", "Insert"),
            ("vk_home", "Home"),
            ("vk_end", "End"),
            ("vk_prior", "PgUp"),
            ("vk_next", "PgDn"),
            ("vk_capital", "CapsLock"),
            ("vk_lshift", "Left Shift"),
            ("vk_rshift", "Right Shift"),
            ("vk_lcontrol", "Left Ctrl"),
            ("vk_rcontrol", "Right Ctrl"),
            ("vk_lmenu", "Left Alt"),
            ("vk_rmenu", "Right Alt"),
            ("vk_lwin", "Win"),
            ("vk_rwin", "Win"),
            ("vk_snapshot", "PrtSc"),
            ("vk_scroll", "ScrollLock"),
            ("vk_pause", "Pause"),
            ("vk_numlock", "NumLock"),
            ("vk_decimal", "Num."),
            ("vk_multiply", "Num*"),
            ("vk_add", "Num+"),
            ("vk_subtract", "Num-"),
            ("vk_divide", "Num/"),
            ("up", "↑"),
            ("down", "↓"),
            ("left", "←"),
            ("right", "→"),
            ("/", "/"),
            ("_", "—"),
            ("vk_oem_plus", "="),
            ("vk_oem_minus", "-"),
            ("vk_oem_comma", ","),
            ("vk_oem_period", "."),
            ("vk_oem_1", ";"),
            ("vk_oem_2", "/"),
            ("vk_oem_3", "`"),
            ("vk_oem_4", "["),
            ("vk_oem_5", "\\"),
            ("vk_oem_6", "]"),
            ("vk_oem_7", "'"),
        ];
        for (k, v) in pairs {
            m.insert(k.to_string(), v.to_string());
        }
        for i in 0..=9 {
            m.insert(format!("vk_numpad{i}"), format!("Num{i}"));
        }
        for i in 1..=12 {
            m.insert(format!("vk_f{i}"), format!("F{i}"));
        }
        m
    })
}

fn human_to_raw_map() -> &'static HashMap<String, String> {
    static MAP: OnceLock<HashMap<String, String>> = OnceLock::new();
    MAP.get_or_init(|| {
        let mut m = HashMap::new();
        let pairs = [
            ("↑", "VK_UP"),
            ("up", "VK_UP"),
            ("↓", "VK_DOWN"),
            ("down", "VK_DOWN"),
            ("←", "VK_LEFT"),
            ("left", "VK_LEFT"),
            ("→", "VK_RIGHT"),
            ("right", "VK_RIGHT"),
            ("space", "VK_SPACE"),
            ("enter", "VK_RETURN"),
            ("esc", "VK_ESCAPE"),
            ("tab", "VK_TAB"),
            ("backspace", "VK_BACK"),
            ("del", "VK_DELETE"),
            ("insert", "VK_INSERT"),
            ("home", "VK_HOME"),
            ("end", "VK_END"),
            ("pgup", "VK_PRIOR"),
            ("pgdn", "VK_NEXT"),
            ("capslock", "VK_CAPITAL"),
            ("numlock", "VK_NUMLOCK"),
            ("mouse left", "VK_LBUTTON"),
            ("mouse right", "VK_RBUTTON"),
            ("mouse middle", "VK_MBUTTON"),
        ];
        for (k, v) in pairs {
            m.insert(k.to_string(), v.to_string());
        }
        for i in 1..=12 {
            m.insert(format!("f{i}"), format!("VK_F{i}"));
        }
        for i in 0..=9 {
            m.insert(format!("num{i}"), format!("VK_NUMPAD{i}"));
        }
        m
    })
}

fn vk_to_human(token: &str) -> String {
    let name = &token[3..];
    name.split('_')
        .filter(|w| !w.is_empty())
        .map(|w| {
            let mut chars = w.chars();
            match chars.next() {
                Some(first) => format!("{}{}", first.to_uppercase(), chars.as_str()),
                None => String::new(),
            }
        })
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn humanize_key(raw: &str) -> String {
    let raw = raw.trim();
    if raw.is_empty() || raw == "_" {
        return "—".to_string();
    }
    let mut modifiers = Vec::new();
    let mut keys = Vec::new();
    let km = key_map();

    for part in raw.split_whitespace() {
        let lower = part.to_lowercase();
        match lower.as_str() {
            "ctrl" => modifiers.push("Ctrl".to_string()),
            "shift" => modifiers.push("Shift".to_string()),
            "alt" => modifiers.push("Alt".to_string()),
            "no_ctrl" | "no_shift" | "no_alt" | "no_modifiers" => {}
            _ => {
                if let Some(mapped) = km.get(&lower) {
                    keys.push(mapped.clone());
                } else if lower.starts_with("vk_") {
                    keys.push(vk_to_human(&lower));
                } else if part.chars().count() > 1 {
                    keys.push(part.to_uppercase());
                } else {
                    keys.push(part.to_string());
                }
            }
        }
    }

    if keys.is_empty() && modifiers.is_empty() {
        return raw.to_string();
    }
    let mut all = modifiers;
    all.extend(keys);
    all.join("+")
}

pub fn human_to_raw(human: &str) -> String {
    let mut present = HashSet::new();
    let mut key_parts = Vec::new();
    for part in human.split('+') {
        let trimmed = part.trim();
        if trimmed.is_empty() {
            continue;
        }
        let lower = trimmed.to_lowercase();
        if matches!(lower.as_str(), "ctrl" | "shift" | "alt") {
            present.insert(lower);
        } else {
            key_parts.push(trimmed);
        }
    }

    let mut raw_parts = Vec::new();
    for m in ["ctrl", "shift", "alt"] {
        if present.contains(m) {
            raw_parts.push(m.to_string());
        } else {
            raw_parts.push(format!("no_{m}"));
        }
    }

    let rev = human_to_raw_map();
    for kp in key_parts {
        let kl = kp.to_lowercase();
        if let Some(mapped) = rev.get(&kl) {
            raw_parts.push(mapped.clone());
        } else if kl.starts_with("vk_") {
            raw_parts.push(kp.to_uppercase());
        } else if kl.chars().count() == 1 {
            raw_parts.push(kl);
        } else {
            raw_parts.push(kp.to_string());
        }
    }

    raw_parts.join(" ")
}

fn is_mouse_key(raw: &str) -> bool {
    raw.split_whitespace().any(|t| {
        matches!(
            t.to_lowercase().as_str(),
            "vk_lbutton" | "vk_rbutton" | "vk_mbutton"
        )
    })
}

fn shortcut_label(index: i32, section_name: Option<&str>, var: Option<&str>) -> String {
    let base = if let Some(sec) = section_name {
        if let Some(rest) = sec.strip_prefix('$') {
            var.unwrap_or(rest).to_string()
        } else {
            sec.to_string()
        }
    } else if let Some(v) = var {
        v.to_string()
    } else {
        format!("Swap {index}")
    };

    base.split(|c: char| c == '_' || c == '.' || c.is_whitespace())
        .filter(|w| !w.is_empty())
        .map(|w| {
            let mut chars = w.chars();
            match chars.next() {
                Some(first) => format!("{}{}", first.to_uppercase(), chars.as_str()),
                None => String::new(),
            }
        })
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn find_ini_files(mod_folder: &Path) -> Vec<PathBuf> {
    if !mod_folder.is_dir() {
        return Vec::new();
    }
    let mut files: Vec<PathBuf> = WalkDir::new(mod_folder)
        .into_iter()
        .filter_map(|e| e.ok())
        .filter(|e| e.file_type().is_file())
        .filter(|e| {
            e.path()
                .extension()
                .and_then(|ext| ext.to_str())
                .map(|ext| ext.eq_ignore_ascii_case("ini"))
                .unwrap_or(false)
        })
        .filter(|e| {
            e.file_name()
                .to_str()
                .map(|name| !backup_file_re().is_match(name))
                .unwrap_or(true)
        })
        .map(|e| e.into_path())
        .collect();
    files.sort();
    files
}

struct ParsedSection {
    index: i32,
    raw_keys: Vec<String>,
    var: Option<String>,
    section_name: Option<String>,
}

fn parse_key_swaps(content: &str) -> Vec<ParsedSection> {
    let mut out = Vec::new();
    let mut inside = false;
    let mut index = -1i32;
    let mut raw_keys: Vec<String> = Vec::new();
    let mut var: Option<String> = None;
    let mut section_name: Option<String> = None;

    for line in content.lines() {
        let stripped = line.trim();
        if stripped.is_empty() || stripped.starts_with(';') {
            continue;
        }
        if let Some(caps) = key_swap_re().captures(stripped) {
            if inside && !raw_keys.is_empty() {
                out.push(ParsedSection {
                    index,
                    raw_keys: std::mem::take(&mut raw_keys),
                    var: var.take(),
                    section_name: section_name.take(),
                });
            }
            inside = true;
            index = caps[1].parse::<i32>().unwrap_or(-1);
            section_name = None;
            raw_keys.clear();
            var = None;
            continue;
        }
        if let Some(caps) = generic_key_re().captures(stripped) {
            if inside && !raw_keys.is_empty() {
                out.push(ParsedSection {
                    index,
                    raw_keys: std::mem::take(&mut raw_keys),
                    var: var.take(),
                    section_name: section_name.take(),
                });
            }
            inside = true;
            index = -1;
            let cap1 = caps.get(1).map(|m| m.as_str()).unwrap_or("");
            section_name = Some(if !cap1.is_empty() {
                cap1.to_string()
            } else {
                let full = &caps[0];
                full[4..full.len().saturating_sub(1)].to_string()
            });
            raw_keys.clear();
            var = None;
            continue;
        }
        if inside && stripped.starts_with('[') {
            if !raw_keys.is_empty() {
                out.push(ParsedSection {
                    index,
                    raw_keys: std::mem::take(&mut raw_keys),
                    var: var.take(),
                    section_name: section_name.take(),
                });
            }
            inside = false;
            continue;
        }
        if inside {
            if let Some(caps) = key_line_re().captures(stripped) {
                raw_keys.push(caps[1].trim().to_string());
                continue;
            }
            if var.is_none() {
                if let Some(caps) = var_re().captures(stripped) {
                    var = Some(caps[1].to_string());
                }
            }
        }
    }

    if inside && !raw_keys.is_empty() {
        out.push(ParsedSection {
            index,
            raw_keys,
            var,
            section_name,
        });
    }
    out
}

pub fn parse_shortcuts(mod_folder: &Path) -> Vec<ShortcutEntry> {
    let ini_files = find_ini_files(mod_folder);
    if ini_files.is_empty() {
        return Vec::new();
    }
    let mut seen = HashSet::new();
    let mut entries = Vec::new();

    for ini_path in ini_files {
        let Ok(bytes) = fs::read(&ini_path) else {
            continue;
        };
        let content = String::from_utf8_lossy(&bytes);
        let content = content.trim_start_matches('\u{feff}');
        let ini_str = ini_path.to_string_lossy().to_string();

        for sec in parse_key_swaps(content) {
            let label = shortcut_label(sec.index, sec.section_name.as_deref(), sec.var.as_deref());
            for raw_key in sec.raw_keys {
                if is_mouse_key(&raw_key) {
                    continue;
                }
                let human = humanize_key(&raw_key);
                if human == "—" {
                    continue;
                }
                let dedup = format!("{label}|{human}");
                if seen.insert(dedup) {
                    entries.push(ShortcutEntry {
                        label: label.clone(),
                        key: human,
                        ini_path: ini_str.clone(),
                        section_index: sec.index,
                        section_name: sec.section_name.clone().unwrap_or_default(),
                        raw_key,
                    });
                }
            }
        }
    }
    entries
}

pub fn update_key_in_ini(
    ini_path: &Path,
    section_index: i32,
    section_name: &str,
    raw_key: &str,
    new_raw: &str,
) -> Result<(), String> {
    if ini_path.as_os_str().is_empty() {
        return Err("未指定 INI 路径".to_string());
    }
    let bytes = fs::read(ini_path).map_err(|e| format!("读取 INI 失败: {e}"))?;
    if new_raw.contains(['\r', '\n']) || new_raw.split_whitespace().count() < 4 {
        return Err("请指定有效的按键".into());
    }

    let section_pattern = if section_index >= 0 {
        Regex::new(&format!(r"(?i)^\[KeySwap_?{section_index}\]$")).map_err(|e| e.to_string())?
    } else if !section_name.is_empty() {
        Regex::new(&format!(r"(?i)^\[key{}\]", regex::escape(section_name)))
            .map_err(|e| e.to_string())?
    } else {
        return Err("快捷键缺少 INI 节信息".to_string());
    };

    // Keep every other byte, including the original BOM, non-UTF8 comments and mixed line endings.
    let mut offset = 0;
    let mut in_section = false;
    for line in bytes.split_inclusive(|b| *b == b'\n') {
        let text = String::from_utf8_lossy(line);
        let stripped = text.trim_start_matches('\u{feff}').trim();
        if stripped.starts_with('[') {
            in_section = section_pattern.is_match(stripped);
        } else if in_section {
            if let Some(caps) = key_line_re().captures(stripped) {
                if caps[1].trim() == raw_key && !matches!(text, std::borrow::Cow::Owned(_)) {
                    let start = offset + text.len() - text.trim_start().len()
                        + caps.get(1).unwrap().start();
                    let mut out = bytes[..start].to_vec();
                    out.extend_from_slice(new_raw.as_bytes());
                    out.extend_from_slice(&bytes[start + raw_key.len()..]);
                    return crate::filesystem::atomic_write(ini_path, &out);
                }
            }
        }
        offset += line.len();
    }
    Err("未找到原按键，文件可能已被修改，请重新打开快捷键面板".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_humanize_and_round_trip() {
        assert_eq!(humanize_key("no_modifiers /"), "/");
        assert_eq!(humanize_key("no_alt VK_UP"), "↑");
        assert_eq!(humanize_key("CTRL VK_UP"), "Ctrl+↑");
        assert_eq!(humanize_key("shift no_ctrl r 1"), "Shift+r+1");
        assert_eq!(humanize_key("VK_RETURN VK_UP"), "Enter+↑");
        assert_eq!(humanize_key("no_ctrl no_alt no_Shift _"), "—");

        assert_eq!(human_to_raw("Ctrl+7"), "ctrl no_shift no_alt 7");
        assert_eq!(human_to_raw("Shift+r+1"), "no_ctrl shift no_alt r 1");
        assert_eq!(
            human_to_raw("Enter+↑"),
            "no_ctrl no_shift no_alt VK_RETURN VK_UP"
        );
    }

    #[test]
    fn test_parse_and_update_ini() {
        let tmp = std::env::temp_dir().join(format!("mm_test_ini_{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        fs::create_dir_all(&tmp).unwrap();

        fs::write(
            tmp.join("DISABLED_BACKUP_1.ini"),
            "[KeySwap0]\nkey = 1\n$fake = 0,1\n",
        )
        .unwrap();
        let main_ini = tmp.join("main.ini");
        fs::write(
            &main_ini,
            "[KeySwap0]\ncondition = $active == 0\nkey = ctrl no_shift no_alt 6\n$clothes = 0,1\n[KeyBottom]\nkey = n\n$bottom = 0,1\n",
        )
        .unwrap();

        let entries = parse_shortcuts(&tmp);
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].label, "Clothes");
        assert_eq!(entries[0].key, "Ctrl+6");
        assert_eq!(entries[1].label, "Bottom");
        assert_eq!(entries[1].key, "n");

        update_key_in_ini(&main_ini, -1, "Bottom", "n", "no_ctrl shift no_alt b").unwrap();
        let updated = fs::read_to_string(&main_ini).unwrap();
        assert!(updated.contains("key = ctrl no_shift no_alt 6"));
        assert!(updated.contains("key = no_ctrl shift no_alt b"));

        let _ = fs::remove_dir_all(&tmp);
    }
}
