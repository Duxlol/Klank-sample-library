<p align="center">
  <img src="docs/images/startup.gif" width="800" alt="Klank's startup screen: five colored bars moving like a level meter above the name Klank">
</p>

<h3 align="center">Stop digging through folders. Find the sound, drag it into your track.</h3>

<p align="center">
  Klank is a free sample library for Windows. It listens to the sounds you already have, sorts them by kind, tempo and key, and drags them straight into FL Studio.
</p>

<p align="center">
  <a href="https://github.com/Duxlol/Klank-sample-library/releases/latest"><img src="docs/images/download.png" height="60" alt="Download for Windows"></a>
</p>

<p align="center">
  Free and open source · No account · Your sounds stay on your PC
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#good-to-know">Good to know</a> ·
  <a href="#coming-next">Coming next</a> ·
  <a href="#for-developers">For developers</a>
</p>

![Klank's main window: a colored list of sounds with their kind, waveform, tempo and key. A drum loop is playing at the project's tempo.](docs/images/main-window.png)

## What it does

- **Tags everything for you.** Point Klank at your sample folders. It works out what each sound is, from kicks and 808s to pads, vocals and risers, and finds the tempo and key where it can.
- **Finds sounds the way you think.** Filter by kind, key or BPM, search by name, or describe what you want, such as "dusty vinyl snare", and press Enter.
- **Finds more like this one.** Pick a sound you like and click **Find similar**.
- **Fits your project.** Type or tap your BPM, and loops play at that tempo. **Fits my project** hides loops that are too fast or slow, and sounds in a key that clashes.
- **Drags into FL Studio.** Drop a sound on the channel rack, the playlist or a sampler channel. It is always your original file, so your project finds it again later.
- **Keeps your favorites together.** Heart sounds, make collections, and copy a collection to a folder that FL Studio's browser can show.
- **Remembers who to credit.** Klank saves a credits list for a collection, with the author and license of every sound where they are known.
- **Keeps up by itself.** New sounds in your folders appear a few seconds after you put them there.

## A small window on top of your DAW

Press <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>Space</kbd> in any program, and a small Klank opens on top of it. Search, listen, drag, and press the keys again to hide it.

<p align="center">
  <img src="docs/images/small-window.gif" width="340" alt="The small window in use: searching for 92bpm, playing three loops, then picking Drums and Kick">
  &nbsp;
  <img src="docs/images/small-window-filters.png" width="340" alt="The small window with its filters open, showing only sounds that fit a project at 92 BPM in A minor">
</p>

You can choose other keys in the settings. They keep working after you close the main window, because Klank stays next to the clock.

## Get started

1. Download `Klank-Setup` from the [releases page](https://github.com/Duxlol/Klank-sample-library/releases/latest) and open it. You need Windows 10 or 11, but no administrator.
2. Windows may say that it doesn't know the publisher, because Klank isn't signed with a paid certificate. Click **More info**, then **Run anyway**.
3. Choose a folder with sounds. WAV, AIFF, FLAC, MP3 and OGG all work.

You can browse and listen right away while Klank tags your sounds in the background. The first time, it also downloads its AI model (620 MB). After that it works without the internet.

**No sounds yet?** The Sound Collector on the same page downloads free ones, with their authors and licenses. The small collection is about 5 GB. [How to use it](tools/collect_sounds/README.md)

### Useful keys

| Keys | What they do |
|---|---|
| <kbd>↑</kbd> <kbd>↓</kbd> | Play the previous or next sound |
| <kbd>Space</kbd> | Play the sound again |
| <kbd>Ctrl</kbd> + <kbd>F</kbd> | Go to the search box |
| <kbd>Enter</kbd> in the search box | Search by description instead of name |
| <kbd>Esc</kbd> | Stop the sound and go back to the list |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>Space</kbd> | Show or hide the small window |

## Good to know

**Are my files safe?** Klank never changes, moves or deletes your sounds. They are never uploaded. Klank only goes online to download its AI model and to look for updates.

**Is the download safe?** Every build is scanned with Microsoft Defender, and each release lists the checksums of its files. All of the code is here to read.

**Does it work with other DAWs?** FL Studio is the only one we have tested. Klank drags normal files, as File Explorer does, so others may work too. If you try one, [tell us how it went](https://github.com/Duxlol/Klank-sample-library/issues).

**Are the tags always right?** No. When we tested it on 244 sounds without looking at their names, 82% got the right main kind. Clear file names help a lot. The key is often left empty, because no key is better than a wrong one. You can fix any tag, and Klank never overwrites your fix.

**Is there a Mac version?** Not now. Klank is only for Windows.

<details>
<summary><b>Updating, moving and removing Klank</b></summary>

### Update

When there is a new version, Klank shows **Update available**, and one click installs it. To update by hand, run the newer installer. You can update in the middle of tagging, and it continues afterwards.

### Without the installer

`Klank-….zip` on the releases page is the same app. Unzip it and open `Klank.exe`.

To change to the installed app later, close Klank, run the installer, and choose the folder that has your `Klank.exe` (`Sample Library.exe` in version 0.1.0) and `data`. Your library stays, so nothing is tagged again. To have the app somewhere else, move that whole folder before you run the installer.

### From Sample Library 0.1.0

Klank was called Sample Library until version 0.1.0. An update replaces the old program and its shortcuts, and leaves your library where it is. That folder keeps its old name. If you pinned the old app to the taskbar, pin Klank again.

### Quit

Closing the main window leaves Klank running next to the clock. Right-click its icon there to quit. The settings have a switch to quit on closing instead, and one to start Klank with Windows.

### Where your library is

The database and temporary files are in a `data` folder next to the program. Before an update changes the database, Klank saves a copy there as `library.backup.db`. Each new copy replaces the last.

### Remove

Uninstall Klank in Windows' settings. Your library's database stays unless you tick **Delete the application data**. If you only unzipped the app, turn off **Start Klank with Windows** in its settings, quit it, and delete its folder. Your sounds and the folder with your copied collections stay where they are.

</details>

## Coming next

We are working on these. They may still change.

- A free, shared library of sounds that are already tagged
- Quick previews, so that you only download the sounds you use
- A much smaller installer, with the AI as an optional download

[CHANGELOG.md](CHANGELOG.md) has what changed in each version. Got an idea, or found a bug? [Open an issue](https://github.com/Duxlol/Klank-sample-library/issues), we'd love to hear it.

## For developers

Klank is a Python and FastAPI backend with a React interface, in a Tauri desktop app. Sounds and tags are in SQLite, and an open [CLAP model](https://huggingface.co/laion/clap-htsat-unfused) compares sounds with words and with each other.

### Run it from source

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

Open http://127.0.0.1:5173 and paste the path of a folder to import it. `just setup` also downloads Python if you don't have the right version. In the browser you can't drag sounds out or open the small window, because those need the Windows app.

| Command | What it does |
|---|---|
| `just check` | Runs every check. Do this before you open a pull request. |
| `just format` | Fixes formatting and simple lint problems |
| `just package` | Builds the Windows app. Also needs [Rust](https://www.rust-lang.org/tools/install) and PowerShell 7. |
| `just bench` | Times the API with 80,000 made-up sounds, without touching your library |
| `just` | Lists all commands |

To try the newest build without building it, sign in to GitHub, open the latest successful run of [Windows app](https://github.com/Duxlol/Klank-sample-library/actions/workflows/windows-app.yml), and download `klank-installer`.

### Find your way around

| Folder | Contents |
|---|---|
| `backend/` | Python API, database and audio analysis |
| `frontend/` | React interface, with the Tauri desktop app in `src-tauri/` |
| `tools/` | The Sound Collector, and the scripts that build and check the Windows app |
| `docs/` | Decisions, sound sources and how releases are made |

- [The master plan](open_source_sample_library_master_plan.md) has the full design and the order of work.
- [docs/decisions.md](docs/decisions.md) has the decisions made along the way, and how well the tags scored.
- [docs/fl-studio.md](docs/fl-studio.md) has what was tested in FL Studio.
- [docs/releasing.md](docs/releasing.md) has the steps for a new version.

## License

The code is under the [MIT License](LICENSE). It does not cover sounds you import or download, which keep their own licenses.

`Licenses.txt` in the Windows app has the licenses of the free software it contains. The app also contains Microsoft's Visual C++ files, unchanged and under [Microsoft's terms](https://learn.microsoft.com/visualstudio/releases/2026/redistribution).
