// Uses the built Windows app like a person would, then checks that it leaves nothing behind.
// Needs WebView2's debugging port, see .github/workflows/windows-app.yml.
// Run on a throwaway machine: node check.mjs <app folder> <folder of sounds> <screenshot folder>
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { connect } from "./window.mjs";

const [appFolder, soundFolder, screenshotFolder] = process.argv.slice(2);
const sounds = readdirSync(soundFolder).sort();
const allSounds = `${sounds.length} sounds`;
mkdirSync(screenshotFolder, { recursive: true });

function startApp() {
  const started = spawn(path.join(appFolder, "Sample Library.exe"), {
    stdio: ["ignore", "inherit", "inherit"],
  });
  started.on("exit", (code) => console.log("The app ended with code", code));
  return started;
}

/** Types into whichever window is in front, as a person would. */
function sendKeys(keys) {
  const script = `Add-Type -AssemblyName System.Windows.Forms
    [Windows.Forms.SendKeys]::SendWait('${keys}')`;
  execFileSync("powershell", ["-NoProfile", "-Command", script]);
}

function backendIsRunning() {
  const script = "(Get-Process python -ErrorAction SilentlyContinue).Path";
  const paths = execFileSync("powershell", ["-NoProfile", "-Command", script], { encoding: "utf8" });
  return paths.includes(path.join("Sample Library", "backend"));
}

async function waitFor(what, check, seconds = 40) {
  const deadline = Date.now() + seconds * 1000;
  while (Date.now() < deadline) {
    if (await check()) return;
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${what}`);
}

/** The folders where Windows programs usually leave their files. */
function userFolders() {
  const folders = [process.env.APPDATA, process.env.LOCALAPPDATA, process.env.TEMP];
  return folders.flatMap((folder) => readdirSync(folder).map((name) => path.join(folder, name)));
}

const before = new Set(userFolders());

let app = startApp();
let window = await connect();
try {
  await waitFor("the empty library", () => window.shows("Import a folder to begin."));

  await window.click("Import a folder…");
  await sleep(3000);
  await window.screenshot(path.join(screenshotFolder, "1-empty.png"));
  sendKeys(soundFolder);
  await waitFor("the imported sounds", async () => {
    if (await window.shows(allSounds)) return true;
    // The first Enter opens the folder, and a later one chooses it.
    sendKeys("{ENTER}");
    await sleep(2000);
    return false;
  });
  // The list starts again when the import ends, which drops the selection.
  await waitFor("the import to end", () => window.shows("Update"));
  await sleep(1000);
  console.log("ok: imported the folder chosen in the Windows folder window");

  for (const position of sounds.keys()) {
    await window.press("ArrowDown");
    await waitFor(`${sounds[position]} to play`, () =>
      window.evaluate(`
        document.querySelector("[aria-selected=true]")?.parentElement.style.transform ===
          "translateY(${position * 48}px)" &&
        parseFloat(document.querySelector("[aria-selected=true] .bg-orange-400").style.left) > 0`),
    );
  }
  console.log("ok: played every sound with the keyboard");
  await window.screenshot(path.join(screenshotFolder, "2-playing.png"));

  execFileSync("taskkill", ["/PID", String(app.pid)]);
  await waitFor("the app to close", () => app.exitCode !== null);
  await waitFor("the backend to close", () => !backendIsRunning(), 15);
  console.log("ok: closing the window closes the backend");

  app = startApp();
  window = await connect();
  await waitFor("the saved library", () => window.shows(allSounds));
  console.log("ok: the library is still there after a restart");

  app.kill();
  await waitFor("the backend to close", () => !backendIsRunning(), 15);
  console.log("ok: a crash of the window closes the backend too");
} catch (error) {
  writeFileSync(path.join(screenshotFolder, "page.txt"), await window.evaluate("document.body.innerText"));
  await window.screenshot(path.join(screenshotFolder, "failed.png"));
  throw error;
}

const added = userFolders().filter((entry) => !before.has(entry));
console.log("New in the user's folders:", added);
if (added.some((entry) => /sample.?library|webview/i.test(entry))) {
  throw new Error("The app left files outside its own folder");
}
await waitFor("the app's folder to be deletable", () => {
  try {
    rmSync(appFolder, { recursive: true });
    return true;
  } catch {
    return false;
  }
});
console.log("ok: deleting the folder removes everything");
