use std::collections::hash_map::DefaultHasher;
use std::fs;
use std::hash::{Hash, Hasher};
use std::path::{Path, PathBuf};
use std::time::UNIX_EPOCH;

use image::imageops::FilterType;
use percent_encoding::percent_decode_str;
use tauri::http::{header, Request, Response, StatusCode};

use crate::config::ConfigService;
use crate::filesystem::is_inside;

pub fn build_modimg_url(path: &Path, width: Option<u32>) -> String {
    let encoded = percent_encoding::utf8_percent_encode(
        &path.to_string_lossy(),
        percent_encoding::NON_ALPHANUMERIC,
    )
    .to_string();
    let ver = fs::metadata(path)
        .and_then(|m| m.modified())
        .ok()
        .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
        .map(|d| d.as_millis())
        .unwrap_or(0);
    match width {
        Some(w) => format!("http://modimg.localhost/img?p={encoded}&w={w}&v={ver}"),
        None => format!("http://modimg.localhost/img?p={encoded}&v={ver}"),
    }
}

fn cache_dir() -> PathBuf {
    std::env::temp_dir().join("mod-manager-thumb-cache")
}

fn thumb_cache_path(src: &Path, width: u32, mtime_ms: u128) -> PathBuf {
    let mut h = DefaultHasher::new();
    src.hash(&mut h);
    width.hash(&mut h);
    mtime_ms.hash(&mut h);
    cache_dir().join(format!("{:016x}.webp", h.finish()))
}

fn mime_for(path: &Path) -> &'static str {
    match path
        .extension()
        .and_then(|e| e.to_str())
        .map(|s| s.to_lowercase())
        .as_deref()
    {
        Some("png") => "image/png",
        Some("jpg") | Some("jpeg") => "image/jpeg",
        Some("webp") => "image/webp",
        Some("gif") => "image/gif",
        Some("bmp") => "image/bmp",
        _ => "application/octet-stream",
    }
}

pub fn handle_modimg_request(cfg: &ConfigService, req: Request<Vec<u8>>) -> Response<Vec<u8>> {
    let query = req.uri().query().unwrap_or("");
    let mut raw_path = String::new();
    let mut width: Option<u32> = None;

    for pair in query.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            match k {
                "p" => raw_path = percent_decode_str(v).decode_utf8_lossy().into_owned(),
                "w" => width = v.parse::<u32>().ok().filter(|&w| (64..=1600).contains(&w)),
                _ => {}
            }
        }
    }

    if raw_path.is_empty() {
        return Response::builder()
            .status(StatusCode::BAD_REQUEST)
            .body(Vec::new())
            .unwrap();
    }

    let target = PathBuf::from(&raw_path);
    let allowed = cfg.allowed_roots();
    if mime_for(&target) == "application/octet-stream"
        || !allowed.iter().any(|root| is_inside(&target, root))
    {
        return Response::builder()
            .status(StatusCode::FORBIDDEN)
            .body(Vec::new())
            .unwrap();
    }

    if !target.is_file() {
        return Response::builder()
            .status(StatusCode::NOT_FOUND)
            .body(Vec::new())
            .unwrap();
    }

    if let Some(w) = width {
        let mtime_ms = fs::metadata(&target)
            .and_then(|m| m.modified())
            .ok()
            .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
            .map(|d| d.as_millis())
            .unwrap_or(0);
        let cache_file = thumb_cache_path(&target, w, mtime_ms);
        if cache_file.is_file() {
            if let Ok(bytes) = fs::read(&cache_file) {
                return Response::builder()
                    .status(StatusCode::OK)
                    .header(header::CONTENT_TYPE, "image/webp")
                    .header(header::CACHE_CONTROL, "public, max-age=31536000, immutable")
                    .body(bytes)
                    .unwrap();
            }
        }
        if let Ok(img) = image::open(&target) {
            let resized = if img.width() > w {
                let new_h = ((img.height() as f64) * (w as f64 / img.width() as f64))
                    .round()
                    .max(1.0) as u32;
                img.resize(w, new_h, FilterType::Triangle)
            } else {
                img
            };
            let mut out = Vec::new();
            let mut cursor = std::io::Cursor::new(&mut out);
            if resized
                .write_to(&mut cursor, image::ImageFormat::WebP)
                .is_ok()
            {
                let _ = fs::create_dir_all(cache_dir());
                let _ = fs::write(&cache_file, &out);
                return Response::builder()
                    .status(StatusCode::OK)
                    .header(header::CONTENT_TYPE, "image/webp")
                    .header(header::CACHE_CONTROL, "public, max-age=31536000, immutable")
                    .body(out)
                    .unwrap();
            }
        }
    }

    match fs::read(&target) {
        Ok(bytes) => Response::builder()
            .status(StatusCode::OK)
            .header(header::CONTENT_TYPE, mime_for(&target))
            .header(header::CACHE_CONTROL, "public, max-age=3600")
            .body(bytes)
            .unwrap(),
        Err(_) => Response::builder()
            .status(StatusCode::INTERNAL_SERVER_ERROR)
            .body(Vec::new())
            .unwrap(),
    }
}
