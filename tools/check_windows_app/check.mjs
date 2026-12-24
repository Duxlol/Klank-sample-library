// Uses the built Windows app like a person would, then checks that it leaves nothing behind.
// Needs WebView2's debugging port, see .github/workflows/windows-app.yml.
// Run on a throwaway machine: node check.mjs <app folder> <folder of 4 sounds> <screenshot folder>
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { connect } from "./window.mjs";

const [appFolder, soundFolder, screenshotFolder] = process.argv.slice(2);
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
  return execFileSync("tasklist", { encoding: "utf8" }).includes("sample-library-backend");
}

async function waitFor(what, check, seconds = 30) {
  const deadline = Date.now() + seconds * 1000;
  while (Date.now() < deadline) {
    if (await check()) return;
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${what}`);
}

/** Drags a row onto another window. Returns the path of the file that landed, or null. */
async function dragRow(index, ...options) {
  const { x, y } = await window.evaluate(`(() => {
    const { left, top, height } = document.querySelectorAll("[role=option]")[${index}].getBoundingClientRect();
    return { x: Math.round(left + 40), y: Math.round(top + height / 2) };
  })()`);
  const dropLog = path.join(screenshotFolder, "dropped.txt");
  const script = path.join(import.meta.dirname, "drag.ps1");
  execFileSync(
    "powershell",
    ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-AppId", app.pid, "-X", x, "-Y", y,
      "-DropLog", dropLog, ...options],
    { stdio: "inherit" },
  );
  return existsSync(dropLog) ? readFileSync(dropLog, "utf8").replace("\ufeff", "").trim() : null;
}

/** The folders where Windows programs usually leave their files. */
function userFolders() {
  const folders = [process.env.APPDATA, process.env.LOCALAPPDATA, process.env.TEMP];
  return folders.flatMap((folder) => readdirSync(folder).map((name) => path.join(folder, name)));
}

const before = new Set(userFolders());
const dbg = (when) => console.log("DEBUG", when, userFolders().filter((entry) => !before.has(entry)));

let app = startApp();
let window = await connect();
try {
  await waitFor("the empty library", () => window.shows("Import a folder to begin."));

  await sleep(8000); dbg("before dialog");
  await window.click("Import a folder…");
  await sleep(3000);
  await window.screenshot(path.join(screenshotFolder, "1-empty.png"));
  dbg("dialog open");
  sendKeys(soundFolder);
  await waitFor("the imported sounds", async () => {
    if (await window.shows("4 sounds")) return true;
    // The first Enter opens the folder, and a later one chooses it.
    sendKeys("{ENTER}");
    await sleep(2000);
    return false;
  });
  // The list starts again when the import ends, which drops the selection.
  await waitFor("the import to end", () => window.shows("Update"));
  await sleep(1000);
  console.log("ok: imported the folder chosen in the Windows folder window");

  for (const position of [1, 2, 3, 4]) {
    await window.press("ArrowDown");
    await waitFor(`sound ${position} to play`, () =>
      window.evaluate(`
        document.querySelector("[aria-selected=true]")?.parentElement.style.transform ===
          "translateY(${(position - 1) * 48}px)" &&
        parseFloat(document.querySelector("[aria-selected=true] .bg-orange-400").style.left) > 0`),
    );
  }
  console.log("ok: played every sound with the keyboard");
  await window.screenshot(path.join(screenshotFolder, "2-playing.png"));

  dbg("before drag");
  const sounds = readdirSync(soundFolder).sort();
  for (const [index, name] of sounds.entries()) {
    const landed = await dragRow(index);
    if (landed !== path.join(soundFolder, name)) throw new Error(`Dragging ${name} gave ${landed}`);
  }
  console.log("ok: dragged every original file into another window:", sounds);
  if ((await dragRow(0, "-Cancel")) !== null) throw new Error("Esc did not cancel the drag");
  if ((await dragRow(0)) === null) throw new Error("Dragging after Esc did not work");
  console.log("ok: Esc cancels a drag, and the next one works");

  execFileSync("taskkill", ["/PID", String(app.pid)]);
  await waitFor("the app to close", () => app.exitCode !== null);
  await waitFor("the backend to close", () => !backendIsRunning(), 15);
  console.log("ok: closing the window closes the backend");

  app = startApp();
  window = await connect();
  await waitFor("the saved library", () => window.shows("4 sounds"));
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
console.log("DEBUG tree", execFileSync("powershell", ["-NoProfile", "-Command", `Get-ChildItem -Recurse -Force $env:APPDATA\\Mozilla, $env:LOCALAPPDATA\\Mozilla | Select FullName, CreationTime | Format-Table -Auto | Out-String -Width 300; 'NAMED'; Get-ChildItem -Recurse -Force $env:USERPROFILE -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'sample.?library|samplelibrary' } | % FullName`], { encoding: "utf8" }));
console.log("New in the user's folders:", added);
if (added.some((entry) => /sample.?library|webview|_MEI/i.test(entry))) {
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
