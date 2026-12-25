// Throwaway: what the app's memory consists of. node measure.mjs <app folder> <sounds>
import { execFileSync, spawn } from "node:child_process";
import { existsSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { importSounds } from "./steps.mjs";
import { connect } from "./window.mjs";
const [folder, sounds] = process.argv.slice(2);
const data = path.join(folder, "data");
const python = path.join(folder, "backend", "python.exe");
const ps = (script) => execFileSync("powershell", ["-NoProfile", "-Command", script], { encoding: "utf8" }).trim();
let app;
function start(trial, analysis = "off") {
  app = spawn(path.join(folder, "Klank.exe"), { stdio: ["ignore", "inherit", "inherit"],
    env: { ...process.env, KLANK_TRIAL: trial, SAMPLE_LIBRARY_ANALYSIS: analysis } });
}
function parts() {
  const rows = JSON.parse(ps(`$all = Get-CimInstance Win32_Process
    $ids = @(${app.pid})
    do { $n = $ids.Count; $ids = @(${app.pid}) + @($all | ? { $ids -contains $_.ParentProcessId } | % ProcessId | ? { $_ -ne ${app.pid} }) } while ($ids.Count -ne $n)
    $ram = @{}; Get-CimInstance Win32_PerfRawData_PerfProc_Process | % { $ram[[int]$_.IDProcess] = $_.WorkingSetPrivate }
    ConvertTo-Json @($all | ? { $ids -contains $_.ProcessId } | % { @{ name = $_.Name; line = $_.CommandLine; ram = $ram[[int]$_.ProcessId]; set = $_.WorkingSetSize; commit = $_.PrivatePageCount } })`));
  return rows.map(({ name, line, ram, set, commit }) => {
    const type = /--type=(\S+)/.exec(line)?.[1] ?? "";
    const sub = /--utility-sub-type=(\S+)/.exec(line)?.[1] ?? "";
    const role = name === "msedgewebview2.exe" ? `webview ${type || "browser"} ${sub}` : name + (/analysis.worker/.test(line) ? " tagging" : "");
    return { role, ram: Math.round(ram / 1048576), set: Math.round(set / 1048576), commit: Math.round(commit / 1048576) };
  });
}
function report(title) {
  const all = parts();
  const sum = (key) => all.reduce((total, row) => total + row[key], 0);
  console.log(`MEM ${title} | private RAM ${sum("ram")} | private commit ${sum("commit")} | working set (counts shared twice) ${sum("set")}`);
  for (const row of all) console.log(`MEM    ${row.role} | ${row.ram} | ${row.commit} | ${row.set}`);
}
const close = () => ps(`(Get-Process -Id ${app.pid}).CloseMainWindow()`);
async function until(what, seconds = 60) {
  const end = Date.now() + seconds * 1000;
  while (Date.now() < end) { try { if (await what()) return; } catch {} await sleep(50); }
  throw new Error("Timed out: " + what);
}
const text = (words) => async () => (await connectQuick()).shows(words);
let page;
async function connectQuick() { return page; }
async function stop() { ps(`taskkill /F /T /PID ${app.pid}`); await sleep(3000); }

async function scenario(trial, words) {
  start(trial); page = await connect(); await until(text(words)); await sleep(15000);
  report(`[${trial || "as built"}] open`);
  close(); await sleep(25000);
  report(`[${trial || "as built"}] hidden 25 s`);
  const begin = Date.now();
  spawn(path.join(folder, "Klank.exe"), { stdio: "ignore" });
  if (trial.includes("destroy")) page = await connect();
  await until(text(words));
  await until(() => page.evaluate("new Promise((done) => requestAnimationFrame(() => done(true)))"));
  console.log(`MEM [${trial || "as built"}] opened again after ${Date.now() - begin} ms, with starting the second copy`);
  await sleep(3000); report(`[${trial || "as built"}] opened again`);
  await stop();
}
rmSync(data, { recursive: true, force: true });
await importSounds(path.join(folder, "backend"), data, sounds);
writeFileSync(path.join(data, "keep-running.txt"), "yes");
for (const trial of ["", "low", "low,suspend", "destroy", "destroy,nosmall"]) {
  try { await scenario(trial, "Kick Deep.wav"); } catch (error) { console.log("MEM failed", trial, error.message); await stop(); }
}
// The model, and how much tagging takes while it runs.
execFileSync(python, ["-c", `from pathlib import Path
from app.analysis.model_files import CLAP_FILES, download_model
from app.settings import model_dir
download_model(model_dir(), CLAP_FILES, lambda *_: None)`], { env: { ...process.env, SAMPLE_LIBRARY_DATA_DIR: data }, stdio: "inherit" });
start("", "on"); page = await connect();
let most = null;
for (const end = Date.now() + 45000; Date.now() < end; ) {
  const row = parts().find(({ role }) => role.includes("tagging"));
  if (row && (!most || row.commit > most.commit)) most = row;
}
console.log("MEM the tagging process at its highest", JSON.stringify(most));
await stop();
// A made-up library of 80,000 sounds.
rmSync(path.join(data, "library.db"), { force: true });
for (const end of ["-wal", "-shm"]) if (existsSync(path.join(data, "library.db" + end))) rmSync(path.join(data, "library.db" + end));
execFileSync("uv", ["run", "python", "-c", `from pathlib import Path
from app.db.database import connect, migrate
from app.search.words import index_outdated
from tools.made_up_library import fill
c = connect(Path(r"${path.join(data, "library.db")}")); migrate(c); fill(c, 80000); index_outdated(c)`], { cwd: "backend", stdio: "inherit" });
start(""); page = await connect(); await until(text("80,000 sounds"), 120); await sleep(15000);
report("[80,000 sounds] open");
const url = await page.evaluate(`performance.getEntriesByType("resource").find(({ name }) => name.includes("/api/samples"))?.name.split("/api")[0]`);
const get = async (address) => { const begin = Date.now(); const answer = await fetch(url + address); await answer.text(); console.log("MEM", address, answer.status, Date.now() - begin, "ms"); };
await get("/api/samples?q=kick"); await get("/api/samples/counts"); await get("/api/samples/tag-counts"); await sleep(3000);
report("[80,000 sounds] after a search");
await get("/api/samples/1/similar"); await sleep(3000);
report("[80,000 sounds] after Find similar");
await get("/api/samples/by-description?description=dusty%20snare"); await get("/api/samples/by-description?description=warm%20pad"); await sleep(3000);
report("[80,000 sounds] after a described sound");
close(); await sleep(60000);
report("[80,000 sounds] all of that, hidden 60 s");
await stop();
process.exit();
