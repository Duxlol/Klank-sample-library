#![windows_subsystem = "windows"]

mod backend;

use std::{error::Error, fs, sync::Mutex};

use backend::Backend;
use tauri::{Manager, State, WebviewUrl, WebviewWindowBuilder};

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_drag::init())
        .invoke_handler(tauri::generate_handler![backend_url])
        .setup(set_up)
        .run(tauri::generate_context!())
        .expect("the app failed to start");
}

/// Everything the app writes goes into `data` next to the program, so deleting its folder
/// removes all of it.
fn set_up(app: &mut tauri::App) -> Result<(), Box<dyn Error>> {
    let program = std::env::current_exe()?;
    let folder = program.parent().ok_or("the program has no folder")?;
    let data = folder.join("data");
    fs::create_dir_all(&data)?;

    app.manage(Mutex::new(Backend::start(folder, &data)));
    WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
        .title("Sample Library")
        .inner_size(1000.0, 700.0)
        .data_directory(data.join("window"))
        .build()?;
    Ok(())
}

/// Waits until the backend is ready, so it runs outside the thread that draws the window.
#[tauri::command(async)]
fn backend_url(backend: State<'_, Mutex<Backend>>) -> Result<String, String> {
    let mut backend = backend.lock().map_err(|error| error.to_string())?;
    backend.url()
}
