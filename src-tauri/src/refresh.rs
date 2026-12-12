use std::collections::HashSet;
use std::sync::Mutex;
use std::thread;
use std::time::Duration;

use crate::constants::{find_game, DEFAULT_REFRESH_VK};
use crate::models::AutoRefreshConfig;
use crate::winapi;

pub struct RefreshService {
    state: Mutex<RefreshState>,
}

struct RefreshState {
    pending: HashSet<String>,
    enabled: bool,
    on_focus: bool,
    immediate: bool,
    hotkey_vk: u16,
    owner_hwnd: isize,
}

impl Default for RefreshService {
    fn default() -> Self {
        Self {
            state: Mutex::new(RefreshState {
                pending: HashSet::new(),
                enabled: true,
                on_focus: true,
                immediate: false,
                hotkey_vk: DEFAULT_REFRESH_VK,
                owner_hwnd: 0,
            }),
        }
    }
}

impl RefreshService {
    pub fn configure(&self, cfg: &AutoRefreshConfig) {
        let mut st = self.state.lock().unwrap();
        st.enabled = cfg.enabled;
        st.on_focus = cfg.on_focus;
        st.immediate = cfg.immediate;
        st.hotkey_vk = if cfg.hotkey_vk > 0 && cfg.hotkey_vk < 256 {
            cfg.hotkey_vk
        } else {
            DEFAULT_REFRESH_VK
        };
        if !st.enabled || !st.on_focus {
            st.pending.clear();
        }
    }

    pub fn set_owner_hwnd(&self, hwnd: isize) {
        let mut st = self.state.lock().unwrap();
        st.owner_hwnd = hwnd;
    }

    pub fn request(&self, game_name: &str) -> bool {
        if !winapi::available() {
            return false;
        }
        let Some(meta) = find_game(game_name) else {
            return false;
        };
        // Keep the dispatch and queue update under one lock. Polling cannot
        // send the same request while an immediate refresh is in progress.
        let mut st = self.state.lock().unwrap();
        if !st.enabled {
            return false;
        }
        if st.immediate {
            let names: Vec<_> = meta.processes.iter().map(|s| s.to_lowercase()).collect();
            if Self::try_flush_now(&names, st.hotkey_vk, st.owner_hwnd) {
                st.pending.remove(game_name);
                return true;
            }
        }
        if st.on_focus {
            st.pending.insert(game_name.into());
        }
        st.on_focus
    }

    pub fn trigger_manual(&self, game_name: &str) -> Result<(), String> {
        if !winapi::available() {
            return Err("当前平台不支持自动刷新".to_string());
        }
        let meta = find_game(game_name).ok_or_else(|| "未知游戏".to_string())?;
        let names: Vec<String> = meta.processes.iter().map(|s| s.to_lowercase()).collect();
        let mut st = self.state.lock().unwrap();
        if Self::try_flush_now(&names, st.hotkey_vk, st.owner_hwnd) {
            st.pending.remove(game_name);
            Ok(())
        } else {
            Err(format!("未检测到运行中的「{game_name}」窗口"))
        }
    }

    fn try_flush_now(names: &[String], vk: u16, owner_hwnd: isize) -> bool {
        let hwnd = winapi::find_window_for_process(names);
        if hwnd == 0 {
            return false;
        }
        if !winapi::activate_window(hwnd) {
            return false;
        }
        thread::sleep(Duration::from_millis(50));
        let sent = names.contains(&winapi::foreground_process_name().to_lowercase())
            && winapi::send_key(vk, winapi::KEY_HOLD_MS);
        if owner_hwnd != 0 {
            winapi::activate_window(owner_hwnd);
        }
        sent
    }

    pub fn poll(&self) -> bool {
        if !winapi::available() {
            return false;
        }
        let mut st = self.state.lock().unwrap();
        if st.pending.is_empty() || !st.on_focus {
            return false;
        }
        let fg = winapi::foreground_process_name();
        let Some(game) = st
            .pending
            .iter()
            .find(|g| {
                find_game(g)
                    .is_some_and(|meta| meta.processes.iter().any(|p| p.eq_ignore_ascii_case(&fg)))
            })
            .cloned()
        else {
            return false;
        };
        if winapi::send_key(st.hotkey_vk, winapi::KEY_HOLD_MS) {
            st.pending.remove(&game);
            return true;
        }
        false
    }
}

#[cfg(test)]
impl RefreshService {
    pub fn pending_count(&self) -> usize {
        self.state.lock().unwrap().pending.len()
    }
}
