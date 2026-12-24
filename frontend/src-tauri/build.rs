fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&[
            "backend_url",
            "show_folder",
            "hotkey",
            "set_hotkey",
            "show_small_window",
        ]),
    ))
    .expect("failed to prepare the Tauri build");
}
