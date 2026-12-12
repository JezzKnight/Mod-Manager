#[cfg(windows)]
mod imp {
    use std::path::Path;
    use std::thread;
    use std::time::Duration;

    use windows::Win32::Foundation::{BOOL, HWND, LPARAM};
    use windows::Win32::System::Threading::{
        OpenProcess, QueryFullProcessImageNameW, PROCESS_NAME_FORMAT,
        PROCESS_QUERY_LIMITED_INFORMATION,
    };
    use windows::Win32::UI::Input::KeyboardAndMouse::{
        keybd_event, SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYBD_EVENT_FLAGS,
        KEYEVENTF_KEYUP, VIRTUAL_KEY, VK_MENU,
    };
    use windows::Win32::UI::WindowsAndMessaging::{
        EnumWindows, GetForegroundWindow, GetWindowThreadProcessId, IsIconic, IsWindowVisible,
        SetForegroundWindow, ShowWindow, SW_RESTORE,
    };

    pub const KEY_HOLD_MS: u64 = 100;

    pub fn available() -> bool {
        true
    }

    pub fn process_name(pid: u32) -> String {
        if pid == 0 {
            return String::new();
        }
        unsafe {
            let Ok(handle) = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid) else {
                return String::new();
            };
            let mut buf = vec![0u16; 4096];
            let mut size = buf.len() as u32;
            let ok = QueryFullProcessImageNameW(
                handle,
                PROCESS_NAME_FORMAT(0),
                windows::core::PWSTR(buf.as_mut_ptr()),
                &mut size,
            )
            .is_ok();
            let _ = windows::Win32::Foundation::CloseHandle(handle);
            if !ok {
                return String::new();
            }
            let full = String::from_utf16_lossy(&buf[..size as usize]);
            Path::new(&full)
                .file_name()
                .and_then(|n| n.to_str())
                .unwrap_or("")
                .to_string()
        }
    }

    pub fn foreground_process_name() -> String {
        unsafe {
            let hwnd = GetForegroundWindow();
            if hwnd.0.is_null() {
                return String::new();
            }
            let mut pid = 0u32;
            GetWindowThreadProcessId(hwnd, Some(&mut pid));
            process_name(pid)
        }
    }

    struct EnumState {
        wanted: Vec<String>,
        found: isize,
    }

    unsafe extern "system" fn enum_cb(hwnd: HWND, lparam: LPARAM) -> BOOL {
        let state = &mut *(lparam.0 as *mut EnumState);
        if state.found != 0 {
            return BOOL(0);
        }
        let mut pid = 0u32;
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        if pid == 0 {
            return BOOL(1);
        }
        let pname = process_name(pid).to_lowercase();
        if state.wanted.iter().any(|w| w == &pname) && IsWindowVisible(hwnd).as_bool() {
            state.found = hwnd.0 as isize;
            return BOOL(0);
        }
        BOOL(1)
    }

    pub fn find_window_for_process(names: &[String]) -> isize {
        let wanted: Vec<String> = names
            .iter()
            .filter(|s| !s.is_empty())
            .map(|s| s.to_lowercase())
            .collect();
        if wanted.is_empty() {
            return 0;
        }
        let mut state = EnumState { wanted, found: 0 };
        unsafe {
            let _ = EnumWindows(Some(enum_cb), LPARAM(&mut state as *mut EnumState as isize));
        }
        state.found
    }

    pub fn activate_window(hwnd_raw: isize) -> bool {
        if hwnd_raw == 0 {
            return false;
        }
        let hwnd = HWND(hwnd_raw as *mut core::ffi::c_void);
        unsafe {
            if IsIconic(hwnd).as_bool() {
                let _ = ShowWindow(hwnd, SW_RESTORE);
            }
            // Tap Alt to bypass Windows foreground lock
            keybd_event(VK_MENU.0 as u8, 0, KEYBD_EVENT_FLAGS(0), 0);
            let ok = SetForegroundWindow(hwnd).as_bool();
            keybd_event(VK_MENU.0 as u8, 0, KEYEVENTF_KEYUP, 0);
            ok
        }
    }

    fn key_input(vk: u16, key_up: bool) -> INPUT {
        INPUT {
            r#type: INPUT_KEYBOARD,
            Anonymous: INPUT_0 {
                ki: KEYBDINPUT {
                    wVk: VIRTUAL_KEY(vk),
                    wScan: 0,
                    dwFlags: if key_up {
                        KEYEVENTF_KEYUP
                    } else {
                        KEYBD_EVENT_FLAGS(0)
                    },
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        }
    }

    /// Two separate SendInput calls separated by 100ms hold so 3DMigoto's per-frame
    /// GetAsyncKeyState polling reliably detects the keystroke.
    pub fn send_key(vk: u16, hold_ms: u64) -> bool {
        if vk == 0 || vk >= 256 {
            return false;
        }
        let down = [key_input(vk, false)];
        let up = [key_input(vk, true)];
        let size = std::mem::size_of::<INPUT>() as i32;
        unsafe {
            if SendInput(&down, size) != 1 {
                return false;
            }
            thread::sleep(Duration::from_millis(hold_ms));
            SendInput(&up, size) == 1
        }
    }
}

#[cfg(not(windows))]
mod imp {
    pub const KEY_HOLD_MS: u64 = 100;
    pub fn available() -> bool {
        false
    }
    pub fn foreground_process_name() -> String {
        String::new()
    }
    pub fn find_window_for_process(_names: &[String]) -> isize {
        0
    }
    pub fn activate_window(_hwnd_raw: isize) -> bool {
        false
    }
    pub fn send_key(_vk: u16, _hold_ms: u64) -> bool {
        false
    }
}

pub use imp::*;
