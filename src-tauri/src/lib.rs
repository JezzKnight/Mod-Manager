mod archives;
mod commands;
mod config;
mod constants;
mod filesystem;
mod ini_parser;
mod models;
mod refresh;
mod repository;
mod thumbs;
mod winapi;

use std::sync::Arc;
use std::time::Duration;

use tauri::{Emitter, Manager};

use commands::AppState;
use config::{resolve_base_dir, ConfigService};
use constants::REFRESH_POLL_MS;
use refresh::RefreshService;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let base_dir = resolve_base_dir();
    let config_service = Arc::new(ConfigService::new(base_dir));
    let initial_cfg = config_service.load();
    let initial_refresh = config_service.auto_refresh(&initial_cfg);

    let refresh_service = Arc::new(RefreshService::default());
    refresh_service.configure(&initial_refresh);

    let proto_cfg = Arc::clone(&config_service);
    let setup_refresh = Arc::clone(&refresh_service);

    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(AppState {
            config: Arc::clone(&config_service),
            refresh: Arc::clone(&refresh_service),
        })
        .register_asynchronous_uri_scheme_protocol("modimg", move |_ctx, req, responder| {
            let cfg = Arc::clone(&proto_cfg);
            static LIMIT: tokio::sync::Semaphore = tokio::sync::Semaphore::const_new(3);
            tauri::async_runtime::spawn(async move {
                let Ok(permit) = LIMIT.acquire().await else {
                    return;
                };
                tokio::task::spawn_blocking(move || {
                    let _permit = permit;
                    responder.respond(thumbs::handle_modimg_request(&cfg, req));
                })
                .await
                .ok();
            });
        })
        .setup(move |app| {
            #[cfg(windows)]
            if let Some(win) = app.get_webview_window("main") {
                if let Ok(hwnd) = win.hwnd() {
                    setup_refresh.set_owner_hwnd(hwnd.0 as isize);
                }
            }

            let app_handle = app.handle().clone();
            let poll_refresh = Arc::clone(&setup_refresh);
            tauri::async_runtime::spawn(async move {
                let mut ticker = tokio::time::interval(Duration::from_millis(REFRESH_POLL_MS));
                loop {
                    ticker.tick().await;
                    let r = Arc::clone(&poll_refresh);
                    let fired = tokio::task::spawn_blocking(move || r.poll())
                        .await
                        .unwrap_or(false);
                    if fired {
                        let _ = app_handle.emit("refresh:sent", ());
                    }
                }
            });

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::bootstrap,
            commands::get_characters,
            commands::get_mods,
            commands::toggle_mod,
            commands::delete_mod,
            commands::get_shortcuts,
            commands::update_shortcut,
            commands::import_preview,
            commands::import_archives,
            commands::create_character,
            commands::rename_character,
            commands::delete_character,
            commands::import_characters_json,
            commands::import_character_avatar,
            commands::toggle_character_hidden,
            repository::list_repo,
            repository::extract_repo_items,
            repository::move_repo_items,
            repository::delete_repo_items,
            commands::set_active_game,
            commands::set_game_folder,
            commands::set_game_enabled,
            commands::set_repo_folder,
            commands::set_auto_refresh,
            commands::set_ui_prefs,
            commands::trigger_refresh_now,
            commands::open_folder,
            commands::reveal_in_explorer,
            commands::set_always_on_top,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

#[cfg(test)]
mod regression;
