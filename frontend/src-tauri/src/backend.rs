use std::{
    fs::File,
    io::{self, BufRead, BufReader},
    path::Path,
    process::{Child, Command, Stdio},
    time::{SystemTime, UNIX_EPOCH},
};

/// The Python program that holds the library. It closes itself when its input closes, which
/// the system does for us however this app ends, so it never keeps running alone.
pub struct Backend {
    child: io::Result<Child>,
    url: Option<String>,
}

impl Backend {
    pub fn start(folder: &Path, data: &Path) -> Self {
        Self {
            child: spawn(folder, data),
            url: None,
        }
    }

    pub fn url(&mut self) -> Result<String, String> {
        if let Some(url) = &self.url {
            return Ok(url.clone());
        }
        let child = self.child.as_mut().map_err(|error| error.to_string())?;
        let output = child.stdout.as_mut().ok_or("the backend has no output")?;
        let mut port = String::new();
        BufReader::new(output)
            .read_line(&mut port)
            .map_err(|error| error.to_string())?;
        let port: u16 = port
            .trim()
            .parse()
            .map_err(|_| "the backend stopped. See backend.log in the folder of the library")?;
        let url = format!("http://127.0.0.1:{port}");
        self.url = Some(url.clone());
        Ok(url)
    }
}

fn spawn(folder: &Path, data: &Path) -> io::Result<Child> {
    let started = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default();
    let backend = folder.join("backend");
    let mut command = python(&backend);
    command
        .args(["-m", "app.desktop"])
        .env("SAMPLE_LIBRARY_DATA_DIR", data)
        // For the start times in the log.
        .env(
            "SAMPLE_LIBRARY_STARTED_AT",
            started.as_secs_f64().to_string(),
        )
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(File::create(data.join("backend.log"))?);
    command.spawn()
}

/// Only finds the app's own packages, because of the file python313._pth.
#[cfg(windows)]
fn python(backend: &Path) -> Command {
    use std::os::windows::process::CommandExt;
    const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    let mut command = Command::new(backend.join("python.exe"));
    command.creation_flags(CREATE_NO_WINDOW);
    command
}

/// The worker for the tagging gets these settings too, because it is started by this Python.
#[cfg(not(windows))]
fn python(backend: &Path) -> Command {
    let mut command = Command::new(backend.join("python/bin/python3"));
    command
        .env("PYTHONPATH", format!("{0}:{0}/packages", backend.display()))
        .env("PYTHONNOUSERSITE", "1")
        // Files that Python adds inside the app would break its signature.
        .env("PYTHONDONTWRITEBYTECODE", "1");
    command
}
