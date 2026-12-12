use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::process::Command;

use encoding_rs::GBK;

use crate::constants::ARCHIVE_EXTS;
use crate::filesystem::{
    is_inside, is_link, sanitize_folder_name, validate_folder_name, StagingDir,
};

pub fn is_archive_path(path: &Path) -> bool {
    path.extension()
        .and_then(|e| e.to_str())
        .map(|ext| ARCHIVE_EXTS.contains(&ext.to_lowercase().as_str()))
        .unwrap_or(false)
}

fn find_rar_tool() -> Option<PathBuf> {
    if let Some(path) = std::env::var_os("PATH") {
        for dir in std::env::split_paths(&path).filter(|p| p.is_absolute()) {
            for name in ["UnRAR.exe", "WinRAR.exe", "7z.exe"] {
                let exe = dir.join(name);
                if exe.is_file() {
                    return Some(exe);
                }
            }
        }
    }
    let bases = [
        std::env::var("ProgramFiles").unwrap_or_else(|_| r"C:\Program Files".to_string()),
        std::env::var("ProgramFiles(x86)")
            .unwrap_or_else(|_| r"C:\Program Files (x86)".to_string()),
    ];
    for base in bases {
        for rel in [r"WinRAR\UnRAR.exe", r"WinRAR\WinRAR.exe", r"7-Zip\7z.exe"] {
            let candidate = Path::new(&base).join(rel);
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

fn decode_zip_name(raw: &[u8]) -> String {
    if let Ok(s) = std::str::from_utf8(raw) {
        return s.to_string();
    }
    let (cow, _, _) = GBK.decode(raw);
    cow.into_owned()
}

fn safe_rel_path(name: &str) -> Option<PathBuf> {
    let normalized = name.replace('\\', "/");
    if normalized.starts_with('/') {
        return None;
    }
    let mut out = PathBuf::new();
    for part in normalized.split('/') {
        if part.is_empty() || part == "." {
            continue;
        }
        if validate_folder_name(part).ok().as_deref() != Some(part) {
            return None;
        }
        out.push(part);
    }
    if out.as_os_str().is_empty() {
        None
    } else {
        Some(out)
    }
}

fn extract_zip(archive_path: &Path, dest_dir: &Path) -> Result<(), String> {
    let file = fs::File::open(archive_path).map_err(|e| format!("无法打开压缩包: {e}"))?;
    let mut archive = zip::ZipArchive::new(file).map_err(|e| format!("ZIP 读取失败: {e}"))?;

    for i in 0..archive.len() {
        let mut entry = archive
            .by_index(i)
            .map_err(|e| format!("ZIP 条目损坏: {e}"))?;
        let name = decode_zip_name(entry.name_raw());
        if entry.is_dir() && name == "./" {
            continue;
        }
        let rel = safe_rel_path(&name).ok_or_else(|| format!("压缩包中的路径无效：{name}"))?;
        let out_path = dest_dir.join(rel);
        if entry.is_dir() || name.ends_with('/') || name.ends_with('\\') {
            fs::create_dir_all(&out_path).map_err(|e| e.to_string())?;
        } else {
            if let Some(parent) = out_path.parent() {
                fs::create_dir_all(parent).map_err(|e| e.to_string())?;
            }
            let mut outfile = fs::File::create_new(&out_path).map_err(|e| e.to_string())?;
            io::copy(&mut entry, &mut outfile).map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

fn extract_7z(archive_path: &Path, dest_dir: &Path) -> Result<(), String> {
    sevenz_rust::decompress_file_with_extract_fn(archive_path, dest_dir, |entry, reader, _| {
        if entry.is_directory() && matches!(entry.name(), "" | "." | "./") {
            return Ok(true);
        }
        let rel = safe_rel_path(entry.name())
            .ok_or_else(|| sevenz_rust::Error::other("压缩包中的路径无效"))?;
        let dest = dest_dir.join(rel);
        if entry.is_directory() {
            fs::create_dir_all(dest)?;
        } else {
            if let Some(parent) = dest.parent() {
                fs::create_dir_all(parent)?;
            }
            io::copy(reader, &mut fs::File::create_new(dest)?)?;
        }
        Ok(true)
    })
    .map_err(|e| format!("7z 解压失败: {e}"))
}

fn extract_rar(archive_path: &Path, dest_dir: &Path) -> Result<(), String> {
    let exe = find_rar_tool()
        .ok_or_else(|| "未找到可用的解压工具（UnRAR / WinRAR / 7-Zip）".to_string())?;
    let base = exe
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("")
        .to_lowercase();
    let mut cmd = Command::new(&exe);
    if base.starts_with("7z") {
        cmd.arg("x")
            .arg("-y")
            .arg(format!("-o{}", dest_dir.display()))
            .arg(archive_path);
    } else if base.starts_with("unrar") {
        cmd.arg("x").arg("-y").arg(archive_path).arg(dest_dir);
    } else {
        cmd.arg("x")
            .arg("-o+")
            .arg("-y")
            .arg(archive_path)
            .arg(dest_dir);
    }

    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x08000000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    let output = cmd.output().map_err(|e| format!("启动解压工具失败: {e}"))?;
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("RAR 解压失败: {}", stderr.trim()));
    }
    Ok(())
}

pub fn extract_archive(archive_path: &Path, dest_dir: &Path) -> Result<(), String> {
    let ext = archive_path
        .extension()
        .and_then(|e| e.to_str())
        .map(|e| e.to_lowercase())
        .unwrap_or_default();
    if !ARCHIVE_EXTS.contains(&ext.as_str()) {
        return Err(format!("不支持的文件类型: .{ext}"));
    }
    let stage = StagingDir::new(dest_dir.parent().ok_or("目标目录无效")?)?;
    extract_into(archive_path, &stage.0, &ext)?;
    publish(&stage.0, dest_dir)
}

fn extract_into(archive_path: &Path, dest_dir: &Path, ext: &str) -> Result<(), String> {
    match ext {
        "zip" => extract_zip(archive_path, dest_dir),
        "7z" => extract_7z(archive_path, dest_dir),
        "rar" => extract_rar(archive_path, dest_dir),
        _ => Err("不支持的文件类型".to_string()),
    }
}

fn publish(src: &Path, dest: &Path) -> Result<(), String> {
    if dest.try_exists().map_err(|e| e.to_string())? {
        return Err(format!("已存在同名项目：{}", dest.display()));
    }
    fs::rename(src, dest).map_err(|e| e.to_string())
}

pub fn move_item(src: &Path, dest: &Path) -> Result<(), String> {
    let parent = dest.parent().ok_or("目标目录无效")?;
    if is_inside(parent, src) || parent.canonicalize().ok() == src.canonicalize().ok() {
        return Err("不能将目录移动到自身内部".into());
    }
    if dest.try_exists().map_err(|e| e.to_string())? {
        return Err("目标已存在".into());
    }
    match fs::rename(src, dest) {
        Ok(()) => return Ok(()),
        Err(e) if e.kind() == io::ErrorKind::CrossesDevices => {}
        Err(e) => return Err(e.to_string()),
    }
    let stage = StagingDir::new(parent)?;
    let copy = stage.0.join("copy");
    copy_recursively(src, &copy)?;
    publish(&copy, dest)?;
    if src.is_dir() {
        fs::remove_dir_all(src)
    } else {
        fs::remove_file(src)
    }
    .map_err(|e| format!("已复制，无法移除源文件：{e}"))
}

fn copy_recursively(src: &Path, dest: &Path) -> Result<(), String> {
    if is_link(src) {
        return Err("不支持跨盘移动链接".into());
    }
    if src.is_dir() {
        fs::create_dir_all(dest).map_err(|e| e.to_string())?;
        for entry in fs::read_dir(src).map_err(|e| e.to_string())? {
            let entry = entry.map_err(|e| e.to_string())?;
            copy_recursively(&entry.path(), &dest.join(entry.file_name()))?;
        }
    } else {
        if let Some(p) = dest.parent() {
            fs::create_dir_all(p).map_err(|e| e.to_string())?;
        }
        fs::copy(src, dest).map_err(|e| e.to_string())?;
    }
    Ok(())
}

/// Extract one archive into character_dir with smart top-level folder detection.
pub fn extract_single_archive_to_character(
    character_dir: &Path,
    archive_path: &Path,
) -> Result<String, String> {
    if !character_dir.is_dir() {
        return Err("请先选择一个有效的角色".to_string());
    }
    let base = archive_path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("archive")
        .to_string();
    if !archive_path.is_file() {
        return Err(format!("文件不存在: {base}"));
    }
    if !is_archive_path(archive_path) {
        return Err(format!("不支持的文件类型: {base}"));
    }

    let stage = StagingDir::new(character_dir)?;
    let tmp = stage.0.join("content");
    extract_archive(archive_path, &tmp)?;
    let entries: Vec<String> = fs::read_dir(&tmp)
        .map_err(|e| e.to_string())?
        .filter_map(|e| e.ok())
        .filter_map(|e| e.file_name().into_string().ok())
        .filter(|n| !n.starts_with('.') && n != "__MACOSX")
        .collect();
    if entries.is_empty() {
        return Err(format!("压缩包为空: {base}"));
    }

    let single_dir = entries.len() == 1 && tmp.join(&entries[0]).is_dir();
    let target_name = if single_dir {
        entries[0].clone()
    } else {
        let stem = archive_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("MOD");
        sanitize_folder_name(stem)
    };

    if validate_folder_name(&target_name)? != target_name {
        return Err("压缩包名称无效".into());
    }
    let dest = character_dir.join(&target_name);
    let src = if single_dir {
        tmp.join(&target_name)
    } else {
        tmp
    };
    if is_link(&src) {
        return Err("压缩包根目录不能为链接".into());
    }
    publish(&src, &dest)?;
    Ok(target_name)
}
