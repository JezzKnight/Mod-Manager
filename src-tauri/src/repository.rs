use crate::{
    archives::{extract_archive, is_archive_path, move_item},
    commands::AppState,
    filesystem::{is_child, validate_folder_name},
    models::{BatchOpResult, RepoItem},
};
use std::{fs, path::Path, sync::Arc, time::UNIX_EPOCH};
use tauri::State;

#[tauri::command]
pub async fn list_repo(state: State<'_, AppState>) -> Result<Vec<RepoItem>, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let cfg = cfg_svc.load();
        let repo_str = cfg.repo_folder.unwrap_or_default();
        let repo = Path::new(&repo_str);
        if repo_str.is_empty() || !repo.is_dir() {
            return Vec::new();
        }
        let Ok(entries) = fs::read_dir(repo) else {
            return Vec::new();
        };
        let mut items: Vec<RepoItem> = entries
            .filter_map(|e| e.ok())
            .filter_map(|e| {
                let name = e.file_name().into_string().ok()?;
                if name.starts_with('.') {
                    return None;
                }
                let path = e.path();
                if !is_child(&path, repo) {
                    return None;
                }
                let meta = e.metadata().ok()?;
                let is_dir = meta.is_dir();
                let is_archive = !is_dir && is_archive_path(&path);
                let size = if is_dir { 0 } else { meta.len() };
                let modified_ms = meta
                    .modified()
                    .ok()
                    .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
                    .map(|d| d.as_millis() as u64)
                    .unwrap_or(0);
                Some(RepoItem {
                    name,
                    path: path.to_string_lossy().to_string(),
                    is_dir,
                    is_archive,
                    size,
                    modified_ms,
                })
            })
            .collect();
        items.sort_by(|a, b| {
            b.is_dir
                .cmp(&a.is_dir)
                .then_with(|| a.name.to_lowercase().cmp(&b.name.to_lowercase()))
        });
        items
    })
    .await
    .map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn extract_repo_items(
    state: State<'_, AppState>,
    paths: Vec<String>,
) -> Result<BatchOpResult, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let cfg = cfg_svc.load();
        let repo_str = cfg.repo_folder.unwrap_or_default();
        let repo_root = Path::new(&repo_str);
        let mut succeeded = Vec::new();
        let mut failed = Vec::new();
        for p in paths {
            let src = Path::new(&p);
            if !is_child(src, repo_root) || !src.is_file() {
                failed.push(format!("无效路径: {p}"));
                continue;
            }
            let stem = src
                .file_stem()
                .and_then(|s| s.to_str())
                .unwrap_or("archive");
            if validate_folder_name(stem).ok().as_deref() != Some(stem) {
                failed.push(format!("无效的文件名：{stem}"));
                continue;
            }
            let dest_dir = src.parent().unwrap_or(repo_root).join(stem);
            if dest_dir.exists() {
                failed.push(format!("已存在同名文件夹: {stem}"));
                continue;
            }
            match extract_archive(src, &dest_dir) {
                Ok(_) => succeeded.push(
                    src.file_name()
                        .unwrap_or_default()
                        .to_string_lossy()
                        .to_string(),
                ),
                Err(e) => {
                    failed.push(format!("{stem}: {e}"));
                }
            }
        }
        Ok(BatchOpResult { succeeded, failed })
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn move_repo_items(
    state: State<'_, AppState>,
    paths: Vec<String>,
    dest_character_path: String,
) -> Result<BatchOpResult, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let cfg = cfg_svc.load();
        let repo_str = cfg.repo_folder.unwrap_or_default();
        let repo_root = Path::new(&repo_str);
        let dest_root = Path::new(&dest_character_path);
        if !cfg_svc.is_character_dir(dest_root) {
            return Err("目标角色目录不存在".to_string());
        }
        let mut succeeded = Vec::new();
        let mut failed = Vec::new();
        for p in paths {
            let src = Path::new(&p);
            if !is_child(src, repo_root) || !src.exists() {
                failed.push(format!("无效路径: {p}"));
                continue;
            }
            let Some(name) = src.file_name() else {
                continue;
            };
            let target = dest_root.join(name);
            if target.exists() {
                failed.push(format!("目标已存在: {}", name.to_string_lossy()));
                continue;
            }
            match move_item(src, &target) {
                Ok(()) => succeeded.push(name.to_string_lossy().into_owned()),
                Err(e) => failed.push(format!("{}: {e}", name.to_string_lossy())),
            }
        }
        Ok(BatchOpResult { succeeded, failed })
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn delete_repo_items(
    state: State<'_, AppState>,
    paths: Vec<String>,
) -> Result<BatchOpResult, String> {
    let cfg_svc = Arc::clone(&state.config);
    tokio::task::spawn_blocking(move || {
        let cfg = cfg_svc.load();
        let repo_str = cfg.repo_folder.unwrap_or_default();
        let repo_root = Path::new(&repo_str);
        let mut succeeded = Vec::new();
        let mut failed = Vec::new();
        for p in paths {
            let target = Path::new(&p);
            if !is_child(target, repo_root) || !target.exists() {
                failed.push(format!("无效路径: {p}"));
                continue;
            }
            let res = if target.is_dir() {
                fs::remove_dir_all(target)
            } else {
                fs::remove_file(target)
            };
            match res {
                Ok(_) => succeeded.push(
                    target
                        .file_name()
                        .unwrap_or_default()
                        .to_string_lossy()
                        .to_string(),
                ),
                Err(e) => failed.push(e.to_string()),
            }
        }
        Ok(BatchOpResult { succeeded, failed })
    })
    .await
    .map_err(|e| e.to_string())?
}
