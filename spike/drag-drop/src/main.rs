#![windows_subsystem = "windows"]

use std::{fs, path::PathBuf};
use tauri::Manager;

const TEST_WAV: &[u8] = include_bytes!("../assets/drag-test.wav");

/// FL Studio projects can reference the dropped file, so it lives in the app
/// data folder rather than a temporary one.
#[tauri::command]
fn test_wav_path(app: tauri::AppHandle) -> Result<PathBuf, String> {
    let dir = app.path().app_data_dir().map_err(|e| e.to_string())?;
    let path = dir.join("drag-test.wav");
    if !path.exists() {
        fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
        fs::write(&path, TEST_WAV).map_err(|e| e.to_string())?;
    }
    Ok(path)
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_drag::init())
        .invoke_handler(tauri::generate_handler![test_wav_path])
        .run(tauri::generate_context!())
        .expect("failed to start the drag test app");
}
