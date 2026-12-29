#!/usr/bin/env bash
# Uses the built Mac app like a person would. Run on a throwaway Mac, because it fills the library:
# check.sh <Klank.app> <screenshot folder>
set -euo pipefail
app=$1
screenshots=$2
library="$HOME/Library/Application Support/Klank"
sounds=$(mktemp -d)/Sounds
mkdir -p "$screenshots"
cp -R "$app/Contents/Resources/Test Sounds" "$sounds"
swiftc -o "$(dirname "$sounds")/use" "$(dirname "$0")/use.swift"

wait_for() {
  for _ in $(seq 120); do
    if "${@:2}"; then return; fi
    sleep 0.5
  done
  echo "Timed out waiting for $1"
  cat "$library/backend.log" || true
  screencapture -x "$screenshots/failed.png" || true
  exit 1
}
backend() { pgrep -f "$app/Contents/Resources/backend/python"; }
has_port() { port=$(lsof -a -p "$(backend | head -1)" -iTCP -sTCP:LISTEN -Fn 2>/dev/null | sed -n 's/^n.*://p' | head -1) && [ -n "$port" ]; }
is_gone() { ! backend >/dev/null; }
imported() { curl -s "http://127.0.0.1:$port/api/imports" | grep -q '"status":"finished"'; }
close_app() {
  osascript -e 'tell application "Klank" to quit'
  wait_for "the backend to stop with the app" is_gone
}

open "$app"
wait_for "the backend" has_port
curl -sf "http://127.0.0.1:$port/api/imports" -H 'Content-Type: application/json' -d "{\"folder\": \"$sounds\"}" >/dev/null
wait_for "the import" imported
close_app
echo "ok: the backend stops with the app"

open "$app"
wait_for "the backend" has_port
if ! "$(dirname "$sounds")/use" "$(pgrep -x Klank)" "$sounds/Kick Deep.wav" "$screenshots/playing.png"; then
  cat "$library/backend.log"
  exit 1
fi
close_app
grep 'Start: ' "$library/backend.log"
codesign --verify --deep --strict "$app"
echo "ok: using the app left its signature intact"

# Downloads the packages for the tagging, as the app does when someone wants that.
packages=$app/Contents/Resources/backend
env PYTHONPATH="$packages:$packages/packages" PYTHONDONTWRITEBYTECODE=1 "$packages/python/bin/python3" -c "
from pathlib import Path
from app.analysis.tagger import TaggerFiles
TaggerFiles(Path('$library/models'))._install(lambda done, total: None)"
env PYTHONPATH="$packages:$packages/packages" PYTHONDONTWRITEBYTECODE=1 "$packages/python/bin/python3" \
  tools/check_windows_app/analyze.py "$sounds" "$library"
