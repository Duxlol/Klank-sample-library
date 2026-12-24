use std::{
    fs,
    path::{Path, PathBuf},
    sync::Mutex,
};

use tauri::{App, AppHandle, Manager, Runtime, State};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

/// Not in FL Studio's own shortcut list. Ctrl+Alt+Space is, so it is no alternative.
const FIRST_CHOICE: &str = "Ctrl+Shift+Space";

/// The keys that show or hide the app from any program.
pub struct Hotkey {
    keys: String,
    /// False when another program already uses these keys.
    works: bool,
    file: PathBuf,
}

pub fn set_up(app: &App, data: &Path) {
    let file = data.join("hotkey.txt");
    // The file only exists once other keys were chosen.
    let keys = fs::read_to_string(&file).unwrap_or_else(|_| FIRST_CHOICE.into());
    let works = register(app.handle(), &keys).is_ok();
    app.manage(Mutex::new(Hotkey { keys, works, file }));
}

/// Returns the keys, and whether they work.
#[tauri::command]
pub fn hotkey(hotkey: State<'_, Mutex<Hotkey>>) -> Result<(String, bool), String> {
    let hotkey = hotkey.lock().map_err(|error| error.to_string())?;
    Ok((hotkey.keys.clone(), hotkey.works))
}

/// Uses other keys, such as "Ctrl+Alt+L". When they cannot be used, the old ones stay.
#[tauri::command]
pub fn set_hotkey(
    app: AppHandle,
    hotkey: State<'_, Mutex<Hotkey>>,
    keys: String,
) -> Result<(), String> {
    let mut hotkey = hotkey.lock().map_err(|error| error.to_string())?;
    if hotkey.works && hotkey.keys == keys {
        return Ok(());
    }
    register(&app, &keys)
        .map_err(|_| format!("{keys} cannot be used, or another program uses it."))?;
    if hotkey.works {
        app.global_shortcut()
            .unregister(hotkey.keys.as_str())
            .map_err(|error| error.to_string())?;
    }
    hotkey.keys = keys;
    hotkey.works = true;
    fs::write(&hotkey.file, &hotkey.keys)
        .map_err(|error| format!("The keys work until the app closes, but were not saved: {error}"))
}

fn register(app: &AppHandle, keys: &str) -> Result<(), tauri_plugin_global_shortcut::Error> {
    app.global_shortcut().on_shortcut(keys, |app, _, event| {
        if event.state == ShortcutState::Pressed {
            // Fails only when the window is closing, and then there is nothing to show.
            let _ = show_or_hide(app);
        }
    })
}

fn show_or_hide<R: Runtime>(app: &AppHandle<R>) -> tauri::Result<()> {
    let Some(window) = app.get_webview_window("main") else {
        return Ok(());
    };
    if window.is_focused()? {
        // Minimizing gives the keyboard back to the program behind it, and keeps the app in the
        // taskbar for when the hotkey does not work.
        window.minimize()
    } else {
        window.unminimize()?;
        window.set_focus()
    }
}
