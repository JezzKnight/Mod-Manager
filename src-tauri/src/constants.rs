pub const DISABLED_PREFIX: &str = "DISABLED ";
pub const CONFIG_DIR: &str = "config";
pub const CONFIG_FILE: &str = "mod_manager_config.json";
pub const DEFAULT_REFRESH_VK: u16 = 0x79; // VK_F10
pub const REFRESH_POLL_MS: u64 = 300;
pub const ARCHIVE_EXTS: &[&str] = &["zip", "rar", "7z"];

pub struct GameMeta {
    pub name: &'static str,
    pub icon_dir: &'static str,
    pub accent: &'static str,
    pub processes: &'static [&'static str],
}

pub const GAMES: &[GameMeta] = &[
    GameMeta {
        name: "终末地",
        icon_dir: "ZMD",
        accent: "#eab308",
        processes: &["Endfield.exe"],
    },
    GameMeta {
        name: "鸣潮",
        icon_dir: "MC",
        accent: "#38bdf8",
        processes: &["Client-Win64-Shipping.exe"],
    },
    GameMeta {
        name: "绝区零",
        icon_dir: "ZZZ",
        accent: "#f97316",
        processes: &["ZenlessZoneZero.exe", "ZenlessZoneZeroBeta.exe"],
    },
    GameMeta {
        name: "崩坏:星穹铁道",
        icon_dir: "SR",
        accent: "#a78bfa",
        processes: &["StarRail.exe"],
    },
    GameMeta {
        name: "原神",
        icon_dir: "YS",
        accent: "#34d399",
        processes: &["GenshinImpact.exe", "YuanShen.exe"],
    },
];

pub fn find_game(name: &str) -> Option<&'static GameMeta> {
    GAMES.iter().find(|g| g.name == name)
}
