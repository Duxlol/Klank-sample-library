# Sample Library

A free, open-source desktop sample library for Windows and FL Studio, in the spirit of Splice and FL Cloud. It runs on your own computer, with your own folders and openly licensed sounds.

**Status:** early development. You can import a folder, browse it and listen.

## Planned for the first version

- Import sounds from your folders, and keep the author and license of each one.
- Tag each sound automatically by type, tempo and key.
- Find sounds by filter, keyword or description, and preview them from the keyboard.
- Drag a sound straight into FL Studio.

The [master plan](open_source_sample_library_master_plan.md) has the full design and the order of work. Decisions made along the way are in [docs/decisions.md](docs/decisions.md).

## Run it from source

Install the tools once. On Windows, in PowerShell:

```powershell
winget install --id astral-sh.uv
winget install --id OpenJS.NodeJS.LTS
winget install --id Casey.Just
```

Open a new terminal in the project folder, then:

```shell
just setup
just dev
```

Open http://127.0.0.1:5173. Paste the path of a folder to import it, then browse with Up and Down, and press Space to replay. `just setup` also downloads Python if you don't have the right version.

Run `just check` before opening a pull request. `just` on its own lists every command.

`just bench` times the API with 80,000 made-up sounds. It works in a temporary folder and does not touch your library.

## Layout

| Folder | Contents |
|---|---|
| `backend/` | Python API, database and audio analysis |
| `frontend/` | React interface, and later the Tauri desktop shell |
| `docs/` | Decisions and sound source terms |

## License

The code is under the [MIT License](LICENSE). It does not cover sounds you import or download, which keep their own licenses.
