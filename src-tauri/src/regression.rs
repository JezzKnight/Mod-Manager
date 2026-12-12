use crate::{
    archives::{extract_archive, extract_single_archive_to_character, move_item},
    config::ConfigService,
    constants::GAMES,
    filesystem::{
        child_dir, is_child, safe_listdir_dirs, toggle_in_dir, validate_folder_name, StagingDir,
    },
    ini_parser::{parse_shortcuts, update_key_in_ini},
    refresh::RefreshService,
    thumbs::{build_modimg_url, handle_modimg_request},
};
use std::{fs, io::Write, path::Path};
use tauri::http::Request;

fn workspace() -> StagingDir {
    StagingDir::new(&std::env::temp_dir()).unwrap()
}

#[test]
fn defaults_are_the_three_supported_games() {
    let tmp = workspace();
    let svc = ConfigService::new(tmp.0.clone());
    let cfg = svc.checked_load().unwrap();
    let enabled: Vec<_> = GAMES
        .iter()
        .filter(|g| svc.is_game_enabled(&cfg, g.name))
        .map(|g| g.name)
        .collect();
    assert_eq!(enabled, ["终末地", "鸣潮", "绝区零"]);
}

#[test]
fn python_config_round_trip_preserves_hidden_characters_and_extra_values() {
    let tmp = workspace();
    let svc = ConfigService::new(tmp.0.clone());
    let initial = serde_json::json!({
        "active_game":"鸣朝","games":{"鸣朝":"旧目录"},
        "hidden_characters":{"鸣朝":["甲"]},"character_states":{"鸣朝:甲":{"is_grid":false}},
        "future":{"unknown":1}
    });
    fs::write(svc.config_path(), initial.to_string()).unwrap();
    let cfg = svc.checked_load().unwrap();
    assert_eq!(svc.active_game(&cfg), "鸣潮");
    assert_eq!(svc.game_folder(&cfg, "鸣潮"), "旧目录");
    assert!(svc.hidden_characters(&cfg, "鸣潮").contains("甲"));
    svc.update(|c| {
        c.games.insert("鸣潮".into(), "新目录".into());
    })
    .unwrap();
    let result: serde_json::Value =
        serde_json::from_slice(&fs::read(svc.config_path()).unwrap()).unwrap();
    assert_eq!(result["games"]["鸣朝"], "新目录");
    for k in ["future", "character_states", "active_game"] {
        assert_eq!(result[k], initial[k]);
    }
}

#[test]
fn malformed_config_is_never_overwritten() {
    let tmp = workspace();
    let svc = ConfigService::new(tmp.0.clone());
    fs::write(svc.config_path(), "{broken").unwrap();
    assert!(svc.checked_load().is_err());
    assert!(svc.update(|_| {}).is_err());
    assert_eq!(fs::read_to_string(svc.config_path()).unwrap(), "{broken");
}

#[test]
fn prohibit_root_traversal_and_windows_device_names() {
    let tmp = workspace();
    let root = &tmp.0;
    fs::create_dir_all(root.join("A/B")).unwrap();
    assert!(!is_child(root, root));
    assert!(!is_child(&root.join("A/B"), root));
    for name in [
        ".", "..", "A/B", "A\\B", "CON.txt", "aux", "A.", "LPT1", "NUL", "a:b",
    ] {
        assert!(validate_folder_name(name).is_err(), "{name}");
        assert!(child_dir(root, name).is_err());
    }
    assert!(child_dir(root, "A").is_ok());
}

#[test]
fn toggles_single_or_exclusive_and_preflights_collisions() {
    let tmp = workspace();
    let dir = &tmp.0;
    for name in ["A", "B", "DISABLED C"] {
        fs::create_dir(dir.join(name)).unwrap();
    }
    toggle_in_dir(dir, "A", false).unwrap();
    assert_eq!(safe_listdir_dirs(dir), ["B", "DISABLED A", "DISABLED C"]);
    toggle_in_dir(dir, "DISABLED C", true).unwrap();
    assert_eq!(safe_listdir_dirs(dir), ["C", "DISABLED A", "DISABLED B"]);
    fs::create_dir(dir.join("DISABLED C")).unwrap();
    let old = safe_listdir_dirs(dir);
    assert!(toggle_in_dir(dir, "DISABLED B", true).is_err());
    assert_eq!(safe_listdir_dirs(dir), old);
}

#[test]
fn targeted_ini_update_preserves_bom_non_utf8_and_other_bindings() {
    let tmp = workspace();
    let path = tmp.0.join("main.ini");
    let input =
        b"\xef\xbb\xbf[KeySwap_1]\r\nkey = 3\r\n; \x81\x83\n  Key  =  4  \r\n[KeyHat]\nkey = 4";
    fs::write(&path, input).unwrap();
    let entries = parse_shortcuts(&tmp.0);
    assert_eq!(entries.len(), 3);
    update_key_in_ini(&path, 1, "", "4", "ctrl no_shift no_alt 7").unwrap();
    assert_eq!(fs::read(&path).unwrap(),b"\xef\xbb\xbf[KeySwap_1]\r\nkey = 3\r\n; \x81\x83\n  Key  =  ctrl no_shift no_alt 7  \r\n[KeyHat]\nkey = 4");
    assert!(update_key_in_ini(&path, 1, "", "4", "ctrl no_shift no_alt 8").is_err());
}

fn zip_file(path: &Path, names: &[&str]) {
    let mut zip = zip::ZipWriter::new(fs::File::create(path).unwrap());
    for name in names {
        zip.start_file(*name, zip::write::SimpleFileOptions::default())
            .unwrap();
        zip.write_all(b"content").unwrap();
    }
    zip.finish().unwrap();
}

#[test]
fn archive_layout_conflicts_and_cleanup() {
    let tmp = workspace();
    let dir = tmp.0.join("角色");
    fs::create_dir(&dir).unwrap();
    let zip = tmp.0.join("模组.zip");
    zip_file(&zip, &["外观/main.ini"]);
    assert_eq!(
        extract_single_archive_to_character(&dir, &zip).unwrap(),
        "外观"
    );
    fs::write(dir.join("外观/main.ini"), "mine").unwrap();
    assert!(extract_single_archive_to_character(&dir, &zip).is_err());
    assert_eq!(
        fs::read_to_string(dir.join("外观/main.ini")).unwrap(),
        "mine"
    );
    zip_file(&zip, &["main.ini", "textures/1.dds"]);
    assert_eq!(
        extract_single_archive_to_character(&dir, &zip).unwrap(),
        "模组"
    );
    assert!(dir.join("模组/textures/1.dds").is_file());
    zip_file(&zip, &["valid.ini", "../bad.ini"]);
    assert!(extract_archive(&zip, &dir.join("unpacked")).is_err());
    assert!(!dir.join("bad.ini").exists());
    assert_eq!(fs::read_dir(&dir).unwrap().count(), 2);
    assert!(zip.is_file());
}

#[test]
fn actual_seven_zip_extraction() {
    let tmp = workspace();
    let src = tmp.0.join("source");
    fs::create_dir(&src).unwrap();
    fs::write(src.join("main.ini"), "test").unwrap();
    let archive = tmp.0.join("mod.7z");
    sevenz_rust::compress_to_path(&src, &archive).unwrap();
    let output = tmp.0.join("out");
    extract_archive(&archive, &output).unwrap();
    assert_eq!(fs::read_to_string(output.join("main.ini")).unwrap(), "test");
}

#[test]
fn move_rejects_descendants_and_existing_files() {
    let tmp = workspace();
    let src = tmp.0.join("folder");
    fs::create_dir_all(src.join("nested")).unwrap();
    assert!(move_item(&src, &src.join("nested/copy")).is_err());
    assert!(move_item(&src, &src.join("copy")).is_err());
    let dest = tmp.0.join("folder2");
    move_item(&src, &dest).unwrap();
    assert!(dest.join("nested").is_dir());
}

#[test]
fn image_protocol_and_ini_access_are_scoped() {
    let tmp = workspace();
    let svc = ConfigService::new(tmp.0.clone());
    let root = tmp.0.join("测试 & Mods");
    let folder = root.join("角色/模组");
    fs::create_dir_all(&folder).unwrap();
    svc.update(|c| {
        c.games.insert("鸣潮".into(), root.display().to_string());
    })
    .unwrap();
    let pic = folder.join("preview.png");
    image::DynamicImage::new_rgb8(240, 180).save(&pic).unwrap();
    let ini = folder.join("main.ini");
    fs::write(&ini, "[KeySwap1]").unwrap();
    assert!(svc.check_mod_path(&folder, false).is_ok());
    assert!(svc.check_mod_path(&ini, true).is_ok());
    assert!(svc.check_mod_path(&pic, true).is_err());
    assert!(svc.check_mod_path(&svc.config_path(), true).is_err());
    let get = |path: &Path| {
        handle_modimg_request(
            &svc,
            Request::builder()
                .uri(build_modimg_url(path, Some(128)))
                .body(vec![])
                .unwrap(),
        )
    };
    let result = get(&pic);
    assert_eq!(result.status(), 200);
    assert_eq!(image::load_from_memory(result.body()).unwrap().width(), 128);
    assert_eq!(get(&ini).status(), 403);
    assert_eq!(get(&tmp.0.join("foreign.png")).status(), 403);
}

#[test]
fn refresh_requests_remain_independent() {
    if !crate::winapi::available() {
        return;
    }
    let svc = RefreshService::default();
    assert!(svc.request("终末地"));
    assert!(svc.request("鸣潮"));
    assert!(svc.request("鸣潮"));
    assert_eq!(svc.pending_count(), 2);
    svc.configure(&crate::models::AutoRefreshConfig {
        enabled: false,
        ..Default::default()
    });
    assert_eq!(svc.pending_count(), 0);
}
#[cfg(windows)]
#[test]
#[ignore = "requires installed WinRAR command line tools"]
fn actual_rar_extraction() {
    let tmp = workspace();
    fs::write(tmp.0.join("main.ini"), "test").unwrap();
    let status = std::process::Command::new(
        Path::new(&std::env::var("ProgramFiles").unwrap()).join("WinRAR/Rar.exe"),
    )
    .current_dir(&tmp.0)
    .args(["a", "-idq", "sample.rar", "main.ini"])
    .status()
    .unwrap();
    assert!(status.success());
    let output = tmp.0.join("out");
    extract_archive(&tmp.0.join("sample.rar"), &output).unwrap();
    assert_eq!(fs::read_to_string(output.join("main.ini")).unwrap(), "test");
}
