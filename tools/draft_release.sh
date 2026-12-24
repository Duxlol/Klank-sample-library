#!/usr/bin/env bash
# Drafts a GitHub release from the programs that the Windows checks built. Run by release.yml.
set -euo pipefail
built=$1

version=$(jq -r .version frontend/src-tauri/tauri.conf.json)
collector=$(sed -n 's/^version = "\(.*\)"/\1/p' tools/collect_sounds/pyproject.toml)
if gh release view "v$version" >/dev/null 2>&1; then
  echo "::error::Version $version already has a page. Raise the version in frontend/src-tauri/tauri.conf.json."
  exit 1
fi

files=$(mktemp -d)
cp "$built/sample-library-installer/Sample Library Setup.exe" "$files/Sample-Library-Setup-$version.exe"
# Unlike the zip command, Python marks names such as "Café Kick.wav" in a way that Windows reads.
(cd "$built/sample-library-windows" && python3 -m zipfile -c "$files/Sample-Library-$version.zip" "Sample Library")
(cd "$built/sound-collector-windows" && python3 -m zipfile -c "$files/Sound-Collector-$collector.zip" "Sound Collector")

notes=$(mktemp)
cat > "$notes" <<END
Sample Library $version finds, tags and plays the sounds on your PC, and drags them into FL Studio. It is free, and needs Windows 10 or 11.

| File | What it is |
|---|---|
| \`Sample-Library-Setup-$version.exe\` | **Most people need only this.** It installs the app, without an administrator. |
| \`Sample-Library-$version.zip\` | The same app without an installer. Unzip it and open \`Sample Library.exe\`. |
| \`Sound-Collector-$collector.zip\` | Optional. Downloads free sounds to fill your library. |

None of them is signed, so your browser or Windows may warn about an unknown publisher. These are their SHA-256 checksums:

\`\`\`
$(cd "$files" && sha256sum -- *)
\`\`\`

The first time it tags sounds, the app downloads its AI model (620 MB). After that it works without the internet.

The code is under the MIT License. \`Licenses.txt\` in the app's folder has the licenses of the free software inside. The app also contains Microsoft's Visual C++ files, under [Microsoft's terms](https://learn.microsoft.com/visualstudio/releases/2026/redistribution).
END

gh release create "v$version" --draft --target "$GITHUB_SHA" --title "Sample Library $version" --notes-file "$notes" "$files"/*
