// Installs, updates and removes the app like a person would, and checks the library at each step.
// Needs WebView2's debugging port, see .github/workflows/windows-app.yml.
// Run on a throwaway machine as administrator:
// node installer.mjs <installer> <unzipped app, which is changed> <folder of sounds> <screenshot folder>
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { connect } from "./window.mjs";

const [installer, unzippedApp, soundFolder, screenshotFolder] = process.argv
  .slice(2)
  .map((argument) => path.resolve(argument));
const PROGRAM = "Sample Library.exe";
const defaultFolder = path.join(process.env.LOCALAPPDATA, "Sample Library");
const shortcut = path.join(
  process.env.APPDATA, "Microsoft/Windows/Start Menu/Programs/Sample Library.lnk",
);
const allSounds = `${readdirSync(soundFolder).length} sounds`;
mkdirSync(screenshotFolder, { recursive: true });

function powershell(script) {
  return execFileSync("powershell", ["-NoProfile", "-Command", script], { encoding: "utf8" }).trim();
}

function check(what, passed) {
  if (!passed) throw new Error(`Not true: ${what}`);
  console.log("ok:", what);
}

async function waitFor(what, done, seconds = 60) {
  const deadline = Date.now() + seconds * 1000;
  while (Date.now() < deadline) {
    if (await done()) return;
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${what}`);
}

function install(folder) {
  // The installer wants its folder last and without quotes, even when it has spaces.
  const options = folder ? ["/S", `/D=${folder}`] : ["/S"];
  execFileSync(installer, options, {
    argv0: `"${installer}"`,
    windowsVerbatimArguments: true,
    stdio: "inherit",
  });
}

async function uninstall(folder, ...options) {
  // It continues in a copy of itself, so that it can delete its own file.
  execFileSync(path.join(folder, "uninstall.exe"), ["/S", ...options], { stdio: "inherit" });
  await waitFor("the app to be removed", () => !isListed() && !existsSync(path.join(folder, PROGRAM)));
}

/** Whether Windows' settings list the app. */
function isListed() {
  const key = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Sample Library";
  return powershell(`Test-Path '${key}'`) === "True";
}

function runningFrom(folder) {
  const paths = powershell("(Get-Process python, 'Sample Library' -ErrorAction SilentlyContinue).Path");
  return paths.toLowerCase().includes(folder.toLowerCase());
}

async function useApp(folder, screenshot, expected) {
  const app = spawn(path.join(folder, PROGRAM), { stdio: "ignore" });
  const window = await connect();
  try {
    await waitFor(`"${expected}"`, () => window.shows(expected));
  } finally {
    await window.screenshot(path.join(screenshotFolder, `${screenshot}.png`));
  }
  return app;
}

async function close(app, folder) {
  execFileSync("taskkill", ["/PID", String(app.pid)]);
  await waitFor("the app to close", () => !runningFrom(folder));
}

/** Imports the sounds with the unzipped app, as if it were a version with an older database. */
async function makeOldLibrary() {
  const backend = path.join(unzippedApp, "backend");
  const migrations = path.join(backend, "app/db/migrations");
  rmSync(path.join(migrations, readdirSync(migrations).sort().at(-1)));
  const data = path.join(unzippedApp, "data");
  mkdirSync(data);
  const server = spawn(path.join(backend, "python.exe"), ["-m", "app.desktop"], {
    env: { ...process.env, SAMPLE_LIBRARY_DATA_DIR: data },
    stdio: ["pipe", "pipe", "inherit"],
  });
  const port = await new Promise((resolve) =>
    createInterface({ input: server.stdout }).once("line", (line) => resolve(line.trim())),
  );
  const imports = `http://127.0.0.1:${port}/api/imports`;
  await fetch(imports, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ folder: soundFolder }),
  });
  await waitFor("the import", async () => (await (await fetch(imports)).json())[0].status === "finished");
  server.stdin.end();
  await waitFor("the backend to close", () => server.exitCode !== null);
}

/** Cuts the app's own programs off from the internet. Windows leaves 127.0.0.1 alone. */
function goOffline(folder) {
  const python = path.join(folder, "backend/python.exe");
  const visit = "import urllib.request; urllib.request.urlopen('https://github.com', timeout=10)";
  execFileSync(python, ["-c", visit]);
  powershell(`Set-NetFirewallProfile -All -Enabled True
    foreach ($program in '${path.join(folder, PROGRAM)}', '${path.normalize(python)}') {
      New-NetFirewallRule -DisplayName 'Offline check' -Direction Outbound -Program $program -Action Block | Out-Null
    }`);
  let online = true;
  try {
    execFileSync(python, ["-c", visit], { stdio: "ignore" });
  } catch {
    online = false;
  }
  check("the app has no internet for this check", !online);
}

const listFiles = () =>
  [process.env.APPDATA, process.env.LOCALAPPDATA, path.dirname(shortcut)].flatMap((folder) =>
    readdirSync(folder).map((name) => path.join(folder, name)),
  );

const before = new Set(listFiles());
await makeOldLibrary();
const leftover = path.join(unzippedApp, "backend/app/from_an_old_version.py");
writeFileSync(leftover, "");

install(unzippedApp);
check("the installer took over the unzipped app", isListed() && existsSync(shortcut));
check("nothing of the old version is left", !existsSync(leftover));
goOffline(unzippedApp);
await useApp(unzippedApp, "installed-1-taken-over", allSounds);
check(
  "the library came along, was backed up, and works offline",
  existsSync(path.join(unzippedApp, "data/library.backup.db")),
);

install();
check("updating closes the open app", !runningFrom(unzippedApp));
const app = await useApp(unzippedApp, "installed-2-updated", allSounds);
check("an update finds the app's folder and keeps the library", !existsSync(defaultFolder));
await close(app, unzippedApp);

await uninstall(unzippedApp);
check("uninstalling keeps the library", existsSync(path.join(unzippedApp, "data/library.db")));
check("uninstalling removes the program", !existsSync(path.join(unzippedApp, "backend")));

install();
await useApp(defaultFolder, "installed-3-new", "Add your first folder of sounds");
check("a new installation goes into the person's own folder", isListed());
// Uninstalling while the app is open has to work too.
await uninstall(defaultFolder, "/DELETEAPPDATA");
await waitFor("the library to be deleted", () => !existsSync(defaultFolder));
const added = listFiles().filter((entry) => !before.has(entry));
console.log("New in the person's folders:", added);
check(
  "deleting the application data leaves nothing",
  !added.some((entry) => /sample.?library/i.test(entry)) &&
    powershell("Test-Path HKCU:\\Software\\samplelibrary, 'HKCU:\\Software\\Sample Library'").match(/True/) === null,
);
check("the sounds are untouched", `${readdirSync(soundFolder).length} sounds` === allSounds);
