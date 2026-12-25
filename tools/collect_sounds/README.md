# Sound Collector

Downloads openly licensed sounds and tags them at the same time, with the same analysis as Klank.
It is the first step of Klank's shared sound library. The sources and
their terms are listed in [docs/sources.md](../../docs/sources.md).

## Use it on Windows

1. Unzip the `Sound Collector` folder on a drive with 12 GB free for the small collection, or 80 GB
   for the full one.
2. Double-click `Sound Collector.bat` in it. Windows may warn about a file from the internet. Choose
   **Run**, or **More info** and then **Run anyway**.
3. Type 1 for the small collection or 2 for the full one, then press Enter.
4. Leave the window open until it says it is finished. If anything interrupts it, start it again and
   it continues. If you already have a `Collected Sounds` folder from an earlier version, put it next
   to `Sound Collector.bat`, and only the tagging is done.

The small collection is about 5 GB, for trying out the app: a mix of effects, loops, percussion,
electric guitar and orchestral notes. To get the full one later, start the program from the same
place and choose 2. It keeps the sounds you have and adds the rest.

It creates a `Collected Sounds` folder next to that file:

| File | What it is |
|---|---|
| Folders of audio | The sounds, unchanged from the source |
| `Credits.xlsx` | Every file name with its author, license, source and a credit line to paste |
| `sounds.jsonl` | The same details for the library's importer, one sound per line |
| `_tagging` | The tags in `library.db`, and the AI model of about 620 MB that finds them |
| `finished.txt` | Which sources are done, so starting it again does not download them twice |
| `problems.txt` | Any sounds that were damaged. Only there if something went wrong |

Nothing is installed, and everything stays in that one folder. Downloaded archives are deleted as
soon as their sounds are unpacked. The tagging uses only the computing time that other programs leave
over. Afterwards you can delete everything except `Collected Sounds`.

Do not rename or move the audio before importing it, because `sounds.jsonl` points to it.

## Develop

```
uv sync
uv run pytest
uv run --env-file develop.env python collect.py --set full --only percussion
pwsh package_windows.ps1
```
