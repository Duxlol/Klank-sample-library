// Updates the published version 0.1.0, which was called Sample Library, and checks that only Klank
// is left, with the same library. Needs WebView2's debugging port, see .github/workflows/windows-app.yml.
// Run on a throwaway machine:
// node renamed.mjs <installer of 0.1.0> <new installer> <folder of sounds> <screenshot folder>
import { execFileSync, spawn } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import path from "node:path";
import { check, importSounds, powershell, runInstaller, waitFor } from "./steps.mjs";
import { connect } from "./window.mjs";

const [oldInstaller, newInstaller, soundFolder, screenshotFolder] = process.argv
  .slice(2)
  .map((argument) => path.resolve(argument));
const folder = path.join(process.env.LOCALAPPDATA, "Sample Library");
const allSounds = `${readdirSync(soundFolder).length} sounds`;
const shortcutFolders = [
  path.join(process.env.APPDATA, "Microsoft/Windows/Start Menu/Programs"),
  powershell("[Environment]::GetFolderPath('Desktop')"),
];

function isListed(name) {
  const key = `HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${name}`;
  return powershell(`Test-Path '${key}'`) === "True";
}

function targetOf(shortcut) {
  return powershell(`(New-Object -ComObject WScript.Shell).CreateShortcut('${shortcut}').TargetPath`);
}

async function installOldVersion() {
  runInstaller(oldInstaller, ["/S"]);
  check("version 0.1.0 is installed", isListed("Sample Library"));
  await importSounds(path.join(folder, "backend"), path.join(folder, "data"), soundFolder);
}

async function checkLibrary(screenshot) {
  const window = await connect();
  try {
    await waitFor("the library to open", () => window.shows(allSounds));
  } finally {
    await window.screenshot(path.join(screenshotFolder, `${screenshot}.png`));
  }
}

function checkOnlyKlankIsLeft() {
  check("the program has the new name", existsSync(path.join(folder, "Klank.exe")));
  check("the old program is gone", !existsSync(path.join(folder, "Sample Library.exe")));
  check("Windows lists only the new name", isListed("Klank") && !isListed("Sample Library"));
  for (const shortcuts of shortcutFolders) {
    check(`no old shortcut in ${shortcuts}`, !existsSync(path.join(shortcuts, "Sample Library.lnk")));
    const target = targetOf(path.join(shortcuts, "Klank.lnk"));
    check(`the shortcut in ${shortcuts} opens Klank`, target === path.join(folder, "Klank.exe"));
  }
}

async function uninstall() {
  execFileSync(path.join(folder, "uninstall.exe"), ["/S", "/DELETEAPPDATA"], { stdio: "inherit" });
  await waitFor("everything to be removed", () => !isListed("Klank") && !existsSync(folder));
}

await installOldVersion();
spawn(path.join(folder, "Sample Library.exe"), { stdio: "ignore" });
await checkLibrary("renamed-1-old");
// The same options as the update button of 0.1.0. That button itself only accepts a signed release.
runInstaller(newInstaller, ["/P", "/R", "/UPDATE", "/ARGS", `/D=${folder}`]);
await checkLibrary("renamed-2-updated");
checkOnlyKlankIsLeft();
await uninstall();

await installOldVersion();
// Someone who downloads the new installer does not name a folder.
runInstaller(newInstaller, ["/P"]);
checkOnlyKlankIsLeft();
spawn(path.join(folder, "Klank.exe"), { stdio: "ignore" });
await checkLibrary("renamed-3-installed-by-hand");
await uninstall();
// The app's window would keep this script running.
process.exit();
