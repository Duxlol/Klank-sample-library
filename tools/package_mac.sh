#!/usr/bin/env bash
# Makes "dist/Klank.app" for Macs with an Apple chip. Run it on one with `just package-mac`.
set -euo pipefail
cd "$(dirname "$0")/.."

python_version=3.13.11
parts=dist/mac
backend=$parts/backend
# Has to match tauri.mac-app.conf.json. It also decides which version of each package is used.
export MACOSX_DEPLOYMENT_TARGET=14.0

rm -rf "$parts" dist/Klank.app
mkdir -p "$backend"

(cd frontend && npm run build)
(cd frontend/src-tauri && cargo build --release --locked)

# Python.org only has an installer for Macs. This is the Python that uv uses, which runs from any
# folder. uv checks its checksum.
uv python install --no-bin --install-dir "$parts/python" "cpython-$python_version-macos-aarch64-none"
mv "$parts"/python/cpython-"$python_version"-* "$backend/python"
rm -r "$parts/python"
python=$backend/python/bin/python3
cp "$backend/python/lib/python3.13/LICENSE.txt" "$backend/LICENSE.txt"
# Tools for programmers, and windows that Klank does not use.
(cd "$backend/python" && rm -rf include share lib/tcl* lib/tk* lib/itcl* lib/thread* lib/libtcl* lib/libtk* \
  lib/python3.13/{idlelib,tkinter,turtledemo,ensurepip,test} lib/python3.13/config-3.13-darwin)

temporary=$(mktemp -d)
export_requirements() {
  uv export --project backend --locked --no-dev --quiet "$@"
}
export_requirements --output-file "$temporary/hashed.txt"
uv pip install --target "$backend/packages" --python "$python" --python-platform aarch64-apple-darwin \
  --require-hashes --requirements "$temporary/hashed.txt"
rm -rf "$backend/packages/bin"
"$python" -I tools/collect_licenses.py "$backend/packages" "$parts/Licenses.txt" aarch64-apple-darwin
rsync -a --exclude __pycache__ backend/app "$backend/"
# The app downloads the packages that listen to sounds only for people who want that.
export_requirements --no-hashes --output-file "$temporary/app.txt"
export_requirements --no-hashes --group models --output-file "$temporary/tagger.txt"
list=$PWD/$backend/app/analysis/tagger_packages.json
(cd backend && uv run python -m tools.list_tagger_packages "$temporary/app.txt" "$temporary/tagger.txt" "$list" macos)
(cd backend && uv run python -m tools.make_test_sounds "../$parts/Test Sounds")

# Python prepares each file the first time it loads it, but must not add files to a signed app.
"$python" -m compileall -q --invalidation-mode unchecked-hash -x '/tests?/' "$backend"

release=frontend/src-tauri/target/release
cp "$release/sample-library" "$release/Klank"
rm -rf "$release/bundle"
(cd frontend && npx tauri bundle --bundles app --config src-tauri/tauri.mac-app.conf.json)
mv "$release/bundle/macos/Klank.app" dist/Klank.app
codesign --verify --deep --strict dist/Klank.app
du -sh dist/Klank.app
