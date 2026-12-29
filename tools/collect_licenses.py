"""Writes the licenses of all free software inside the Windows app to one file.

python collect_licenses.py <folder of installed Python packages> <output file>
"""

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.metadata import distributions
from pathlib import Path

ROOT = Path(__file__).parents[1]
LICENSE_NAME = re.compile(r"(licen[cs]e|copying|notice|copyright|thirdparty)", re.IGNORECASE)
NOT_TEXT = {".py", ".pyc", ".json", ".toml", ".html"}


@dataclass(frozen=True)
class Component:
    name: str
    version: str
    license: str
    texts: list[Path]


def license_texts(folder: Path) -> list[Path]:
    return sorted(
        path
        for path in folder.iterdir()
        if path.is_file() and LICENSE_NAME.match(path.name) and path.suffix not in NOT_TEXT
    )


def python_packages(folder: Path) -> Iterator[Component]:
    for package in distributions(path=[str(folder)]):
        details = package.metadata
        license = details.get("License-Expression") or details.get("License") or ""
        # Older packages put the whole text into this field, but also have it as a file.
        license = license if "\n" not in license else ""
        if not license:
            classifiers = details.get_all("Classifier") or []
            names = [c.rpartition(" :: ")[2] for c in classifiers if c.startswith("License ::")]
            license = ", ".join(names)
        texts = [
            Path(str(package.locate_file(file)))
            for file in package.files or []
            if LICENSE_NAME.match(file.name) and file.suffix not in NOT_TEXT
        ]
        yield Component(details["Name"], package.version, license, sorted(texts))


def rust_packages() -> Iterator[Component]:
    folder = ROOT / "frontend/src-tauri"
    platform = ["--filter-platform", "x86_64-pc-windows-msvc"]
    command = ["cargo", "metadata", "--format-version", "1", "--locked", *platform]
    output = subprocess.run(command, cwd=folder, check=True, capture_output=True).stdout
    metadata = json.loads(output)
    for package in metadata["packages"]:
        # Only the app itself has no source.
        if package["source"]:
            texts = license_texts(Path(package["manifest_path"]).parent)
            yield Component(package["name"], package["version"], package["license"] or "", texts)


def javascript_packages() -> Iterator[Component]:
    frontend = ROOT / "frontend"
    lock = json.loads((frontend / "package-lock.json").read_text(encoding="utf-8"))
    for location, package in lock["packages"].items():
        if location and not package.get("dev"):
            name = location.rpartition("node_modules/")[2]
            texts = license_texts(frontend / location)
            yield Component(name, package["version"], package.get("license", ""), texts)


def bundled_models() -> Iterator[Component]:
    text = ROOT / "backend/app/analysis/notes_model_license.txt"
    yield Component("Basic Pitch model", "0.4.0", "Apache-2.0", [text])


def write(components: list[Component], output: Path) -> None:
    components = sorted(components, key=lambda component: component.name.lower())
    parts = [
        (
            "Klank contains this free software. The licenses follow after the list.\n"
            "Python's own license is in backend/LICENSE.txt. The source code of each package is on\n"
            "pypi.org, crates.io or npmjs.com, under the same name and version. The Basic Pitch model\n"
            "is in the package basic-pitch on pypi.org."
        ),
        "\n".join(f"{c.name} {c.version}: {c.license or 'see below'}" for c in components),
    ]
    # Many packages share the same text, so each text appears once.
    users: dict[str, list[str]] = {}
    for component in components:
        for path in component.texts:
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            users.setdefault(text, []).append(component.name)
    for text, names in users.items():
        parts.append(f"{'=' * 80}\n{', '.join(dict.fromkeys(names))}\n\n{text}")
    output.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    packages, output = Path(sys.argv[1]), Path(sys.argv[2])
    found = [
        *python_packages(packages),
        *rust_packages(),
        *javascript_packages(),
        *bundled_models(),
    ]
    unknown = [c.name for c in found if not c.license and not c.texts]
    if unknown:
        raise SystemExit(f"No license found for: {', '.join(unknown)}")
    write(found, output)
    print(f"Wrote the licenses of {len(found)} parts")


if __name__ == "__main__":
    main()
