"""Collects openly licensed sounds once, for the sample library to import later.

Run it again after an interruption and it continues where it stopped.
"""

import argparse
import ctypes
import shutil
import ssl
import sys
import time
import traceback
import urllib.request
import zipfile
import zlib
from pathlib import Path

import certifi

from catalog import Catalog
from download import DownloadError, fetch
from licenses import allowed_license
from sources import SOURCES, Source
from spreadsheet import write_credits

GB = 1_000_000_000
SPARE_BYTES = 5 * GB


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=_program_folder() / "Collected Sounds")
    parser.add_argument("--only", nargs="+", choices=[source.id for source in SOURCES])
    parser.add_argument("--no-pause", action="store_true", help="close without waiting for Enter")
    options = parser.parse_args()
    chosen = [source for source in SOURCES if not options.only or source.id in options.only]

    _trust_known_certificates()
    _keep_windows_awake()
    try:
        succeeded = run(options.folder, chosen)
    except Exception:
        # Without this, a double-clicked window closes before the error can be read.
        traceback.print_exc()
        succeeded = False
    if not options.no_pause:
        input("\nPress Enter to close this window.")
    return 0 if succeeded else 1


def run(root: Path, sources: list[Source]) -> bool:
    downloads = root / "_downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    print(f"Sounds are saved in: {root}")

    catalog = Catalog(root)
    finished = root / "finished.txt"
    done = finished.read_text(encoding="utf-8").split() if finished.exists() else []
    pending = [source for source in sources if source.id not in done]
    missing = bytes_needed(pending, downloads) - shutil.disk_usage(root).free
    # A resumed source already holds some of its sounds, which this first check can't see.
    if missing > 0 and not catalog.records:
        print(f"\nThis drive needs about {missing / GB:.0f} GB more free space.")
        print("Free some up, or move this program to a drive with more room and start it there.")
        return False

    failed = []
    for source in pending:
        try:
            _collect(source, catalog, downloads / source.id)
            with finished.open("a", encoding="utf-8") as file:
                file.write(f"{source.id}\n")
        except (DownloadError, OSError, EOFError, zipfile.BadZipFile) as error:
            print(f"\n{source.name} stopped: {error}")
            failed.append(source.name)
            continue
        shutil.rmtree(downloads / source.id, ignore_errors=True)

    if not failed:
        shutil.rmtree(downloads, ignore_errors=True)
    saved_credits = _save_credits(catalog)
    files = len({record.filepath for record in catalog.records})
    print(f"\nThe collection has {files:,} sounds.")
    if failed:
        print(f"Not finished: {', '.join(failed)}. Start this program again to continue.")
    return saved_credits and not failed


def bytes_needed(sources: list[Source], downloads: Path) -> int:
    """Return the most extra space needed at once, as archives are deleted after unpacking."""
    kept = peak = 0
    for source in sources:
        folder = downloads / source.id
        present = sum(f.stat().st_size for f in folder.glob("*")) if folder.exists() else 0
        archives = max(source.download_bytes - present, 0)
        peak = max(peak, kept + archives + source.unpacked_bytes)
        kept += source.unpacked_bytes
    return peak + SPARE_BYTES if sources else 0


def _collect(source: Source, catalog: Catalog, folder: Path) -> None:
    print(f"\n{source.name}: downloading {source.download_bytes / GB:.1f} GB")
    progress = _Progress()
    paths = {file.name: fetch(file, folder, progress.download) for file in source.files}
    progress.end()

    added = duplicates = rejected = damaged = 0
    for sound in source.sounds(paths):
        if sound.key in catalog:
            duplicates += 1
            continue
        license = allowed_license(sound.license_url)
        if license is None:
            rejected += 1
            continue
        try:
            if catalog.add(sound, license):
                added += 1
            else:
                duplicates += 1
        except (zipfile.BadZipFile, zlib.error) as error:
            damaged += 1
            with (catalog.root / "problems.txt").open("a", encoding="utf-8") as log:
                log.write(f"{sound.key}: {error}\n")
        progress.show(f"  saved {added:,} sounds")
    progress.end()
    print(
        f"  {added:,} added, {duplicates:,} already here, "
        f"{rejected:,} skipped for their license, {damaged:,} damaged"
    )


def _save_credits(catalog: Catalog) -> bool:
    try:
        write_credits(catalog.records, catalog.root / "Credits.xlsx")
    except PermissionError:
        print("\nCredits.xlsx is open in another program. Close it and start this again.")
        return False
    return True


class _Progress:
    def __init__(self) -> None:
        self._last = 0.0
        self._shown = False

    def download(self, name: str, done: int, total: int) -> None:
        self.show(f"  {name}: {done / GB:.2f} of {total / GB:.2f} GB")

    def show(self, text: str) -> None:
        if time.monotonic() - self._last < 0.5:
            return
        self._last = time.monotonic()
        self._shown = True
        print(f"\r{text:<75}", end="", flush=True)

    def end(self) -> None:
        if self._shown:
            print()
        self._shown = False


def _program_folder() -> Path:
    program = sys.executable if getattr(sys, "frozen", False) else __file__
    return Path(program).resolve().parent


def _trust_known_certificates() -> None:
    # Windows only adds some certificates after a browser has met them, so bring our own too.
    context = ssl.create_default_context()
    context.load_verify_locations(certifi.where())
    handler = urllib.request.HTTPSHandler(context=context)
    urllib.request.install_opener(urllib.request.build_opener(handler))


def _keep_windows_awake() -> None:
    if sys.platform == "win32":
        continuous, system_required = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(continuous | system_required)


if __name__ == "__main__":
    sys.exit(main())
