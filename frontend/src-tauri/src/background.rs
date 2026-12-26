//! Keeps the app running by the clock when its window is closed, so that the hotkey always works.

use std::{
    fs,
    path::{Path, PathBuf},
    sync::Mutex,
};

use tauri::{
    App, AppHandle, Emitter, Manager, State, WebviewWindow, WindowEvent, Wry,
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
};
use tauri_plugin_autostart::ManagerExt;
use tauri_plugin_dialog::DialogExt;

use crate::{sleep, small_window};

/// The app starts with this when Windows starts it.
pub const HIDDEN: &str = "--hidden";
const TRAY: &str = "tray";

pub struct Background {
    /// None until the window was closed for the first time, or the person chose.
    keep_running: Option<bool>,
    file: PathBuf,
    /// Tells the new version to show its window, however the old one was started.
    updated: PathBuf,
    language: PathBuf,
    texts: &'static Texts,
    open_item: MenuItem<Wry>,
    quit_item: MenuItem<Wry>,
}

/// What Windows shows outside the page. The page translates everything else.
struct Texts {
    open: &'static str,
    quit: &'static str,
    still_running: &'static str,
    explanation: &'static str,
}

const ENGLISH: Texts = Texts {
    open: "Open Klank",
    quit: "Quit",
    still_running: "Klank is still running",
    explanation: "Klank keeps running next to the clock, so that the keys for the small window \
                  always work.\n\nTo quit, right-click its icon there. In Settings you can choose \
                  to quit when you close the window.",
};

const DUTCH: Texts = Texts {
    open: "Klank openen",
    quit: "Afsluiten",
    still_running: "Klank is nog actief",
    explanation: "Klank blijft actief naast de klok, zodat de toetsen voor het kleine venster \
                  altijd werken.\n\nKlik daar met rechts op het icoon om Klank af te sluiten. Bij \
                  Instellingen kun je kiezen dat Klank stopt als je het venster sluit.",
};

const SPANISH: Texts = Texts {
    open: "Abrir Klank",
    quit: "Salir",
    still_running: "Klank sigue en marcha",
    explanation: "Klank sigue en marcha junto al reloj, para que las teclas de la ventana pequeña \
                  siempre funcionen.\n\nPara salir, haz clic derecho en su icono. En Ajustes \
                  puedes elegir que Klank se cierre al cerrar la ventana.",
};

const PORTUGUESE: Texts = Texts {
    open: "Abrir o Klank",
    quit: "Sair",
    still_running: "O Klank continua aberto",
    explanation: "O Klank continua aberto ao lado do relógio, para que as teclas da janela pequena sempre funcionem.\n\nPara sair, clique com o botão direito no ícone. Em Ajustes você pode escolher que o Klank feche junto com a janela.",
};

const GERMAN: Texts = Texts {
    open: "Klank öffnen",
    quit: "Beenden",
    still_running: "Klank läuft weiter",
    explanation: "Klank läuft neben der Uhr weiter, damit die Tasten für das kleine Fenster immer funktionieren.\n\nZum Beenden klickst du dort mit rechts auf das Symbol. In den Einstellungen kannst du wählen, dass Klank mit dem Fenster beendet wird.",
};

const FRENCH: Texts = Texts {
    open: "Ouvrir Klank",
    quit: "Quitter",
    still_running: "Klank est toujours lancé",
    explanation: "Klank reste lancé à côté de l’horloge, pour que les touches de la petite fenêtre marchent toujours.\n\nPour quitter, faites un clic droit sur son icône. Dans Paramètres, vous pouvez choisir que Klank se ferme avec la fenêtre.",
};

fn texts(language: &str) -> &'static Texts {
    match language {
        "nl" => &DUTCH,
        "es" => &SPANISH,
        "pt" => &PORTUGUESE,
        "de" => &GERMAN,
        "fr" => &FRENCH,
        _ => &ENGLISH,
    }
}

/// Returns whether the main window starts hidden.
pub fn set_up(app: &App, data: &Path) -> tauri::Result<bool> {
    let file = data.join("keep-running.txt");
    let keep_running = fs::read_to_string(&file).ok().map(|text| text == "yes");
    let updated = data.join("updated.txt");
    let was_updated = fs::remove_file(&updated).is_ok();

    // The page saves it here, because the menu can be used before the page is ready.
    let language = data.join("language.txt");
    let texts = texts(&fs::read_to_string(&language).unwrap_or_default());

    let open_item = MenuItem::with_id(app, "open", texts.open, true, None::<&str>)?;
    let quit_item = MenuItem::with_id(app, "quit", texts.quit, true, None::<&str>)?;
    let mut tray = TrayIconBuilder::with_id(TRAY)
        .tooltip("Klank")
        .menu(&Menu::with_items(app, &[&open_item, &quit_item])?)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id().as_ref() {
            "open" => show(app),
            "quit" => quit(app),
            _ => (),
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                show(tray.app_handle());
            }
        });
    if let Some(icon) = app.default_window_icon() {
        tray = tray.icon(icon.clone());
    }
    let keeps = keep_running.unwrap_or(true);
    tray.build(app)?.set_visible(keeps)?;

    app.manage(Mutex::new(Background {
        keep_running,
        file,
        updated,
        language,
        texts,
        open_item,
        quit_item,
    }));
    Ok(keeps && !was_updated && std::env::args().any(|argument| argument == HIDDEN))
}

/// Hides the main window when it is closed, or ends the app if the person wants that.
pub fn follow(window: &WebviewWindow) {
    let main = window.clone();
    window.on_window_event(move |event| match event {
        WindowEvent::CloseRequested { api, .. } => {
            let state = main.state::<Mutex<Background>>();
            let Ok(mut background) = state.lock() else {
                return;
            };
            if background.keep_running == Some(false) {
                return;
            }
            api.prevent_close();
            // The page stops its sound. Both only fail when the app is closing anyway.
            let _ = main.emit_to(main.label(), "hidden", ());
            let _ = main.hide();
            sleep::sleep_soon(&main);
            if background.keep_running.is_none() {
                // Without the file, the note only comes once more.
                let _ = background.save(true);
                explain(main.app_handle(), background.texts);
            }
        }
        // The hidden small window would keep the app running.
        WindowEvent::Destroyed => quit(main.app_handle()),
        _ => (),
    });
}

fn explain(app: &AppHandle, texts: &Texts) {
    app.dialog()
        .message(texts.explanation)
        .title(texts.still_running)
        .show(|_| ());
}

/// Brings the main window to the front, wherever it is.
pub fn show(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        sleep::wake(&window);
        // These only fail when the app is closing.
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

fn quit(app: &AppHandle) {
    // Its place is worth less than closing, so a failure to save it is ignored.
    let _ = small_window::save_place_before_closing(app);
    app.exit(0);
}

pub fn show_after_update(app: &AppHandle) {
    if let Ok(background) = app.state::<Mutex<Background>>().lock() {
        // Without it, the new version may start next to the clock, where it can be opened.
        let _ = fs::write(&background.updated, "");
    }
}

impl Background {
    fn save(&mut self, keep: bool) -> std::io::Result<()> {
        self.keep_running = Some(keep);
        fs::write(&self.file, if keep { "yes" } else { "no" })
    }
}

#[tauri::command]
pub fn keeps_running(background: State<'_, Mutex<Background>>) -> Result<bool, String> {
    let background = background.lock().map_err(|error| error.to_string())?;
    Ok(background.keep_running.unwrap_or(true))
}

#[tauri::command]
pub fn set_keep_running(
    app: AppHandle,
    background: State<'_, Mutex<Background>>,
    keep: bool,
) -> Result<(), String> {
    if let Some(tray) = app.tray_by_id(TRAY) {
        tray.set_visible(keep).map_err(|error| error.to_string())?;
    }
    let mut background = background.lock().map_err(|error| error.to_string())?;
    background
        .save(keep)
        .map_err(|error| format!("This works until the app closes, but was not saved: {error}"))
}

/// Uses the page's language, such as "nl", for the menu next to the clock.
#[tauri::command]
pub fn set_language(
    background: State<'_, Mutex<Background>>,
    language: &str,
) -> Result<(), String> {
    let mut background = background.lock().map_err(|error| error.to_string())?;
    background.texts = texts(language);
    background
        .open_item
        .set_text(background.texts.open)
        .map_err(|error| error.to_string())?;
    background
        .quit_item
        .set_text(background.texts.quit)
        .map_err(|error| error.to_string())?;
    fs::write(&background.language, language).map_err(|error| error.to_string())
}

#[tauri::command]
pub fn starts_with_windows(app: AppHandle) -> Result<bool, String> {
    app.autolaunch()
        .is_enabled()
        .map_err(|error| error.to_string())
}

#[tauri::command]
pub fn set_start_with_windows(app: AppHandle, start: bool) -> Result<(), String> {
    let autostart = app.autolaunch();
    let changed = if start {
        autostart.enable()
    } else {
        autostart.disable()
    };
    changed.map_err(|error| error.to_string())
}
