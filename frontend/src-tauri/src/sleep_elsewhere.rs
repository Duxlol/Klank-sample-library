//! Only the window on Windows can be put to sleep. macOS slows hidden pages down by itself.

use tauri::WebviewWindow;

pub fn sleep_soon(_window: &WebviewWindow) {}

pub fn wake(_window: &WebviewWindow) {}
