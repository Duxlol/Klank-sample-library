use tauri::{App, AppHandle, Manager, Runtime};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

/// Not in FL Studio's own shortcut list. Ctrl+Alt+Space is, so it is no alternative.
const SHOW_OR_HIDE: &str = "Ctrl+Shift+Space";

pub fn register(app: &App) -> Result<(), tauri_plugin_global_shortcut::Error> {
    app.global_shortcut()
        .on_shortcut(SHOW_OR_HIDE, |app, _, event| {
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
