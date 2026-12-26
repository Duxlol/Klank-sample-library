// Throwaway: node many_drags.mjs <app folder> <sounds> <count>
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { importSounds } from "./steps.mjs";
import { connect } from "./window.mjs";
const [folder, soundFolder, count] = process.argv.slice(2);
const start = path.join(soundFolder, "Long Path ");
const longSound = readFileSync(path.join(soundFolder, "HiHat Closed.wav"));
longSound[longSound.length - 1] = 1;
writeFileSync(`${start}${"x".repeat(259 - start.length - 4)}.wav`, longSound);
const sounds = readdirSync(soundFolder, { recursive: true }).map((name) => path.join(soundFolder, name)).filter((file) => path.extname(file))
  .sort((a, b) => (path.basename(a) < path.basename(b) ? -1 : 1));
const out = path.join(process.env.RUNNER_TEMP, "dropped.txt");
const script = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(import.meta.dirname, "drag.ps1")];
let failed = 0;
const gaps = [];
for (let cycle = 0; cycle < Number(count); cycle++) {
rmSync(path.join(folder, "data"), { recursive: true, force: true, maxRetries: 20, retryDelay: 500 });
const started = Date.now();
const app = spawn(path.join(folder, "Klank.exe"), { stdio: ["ignore", "ignore", "ignore"] });
const window = await connect();
const until = async (what, code) => { for (let i = 0; i < 160; i++) { if (await window.evaluate(code)) return; await sleep(250); } throw new Error("Timed out: " + what); };
await until("the empty library", `document.body?.innerText.includes("Add your first folder")`);
await window.evaluate(`{ const { origin } = new URL(performance.getEntriesByType("resource").find(({ name }) => name.includes("/api/")).name);
  fetch(origin + "/api/imports", { method: "POST", headers: { "Content-Type": "application/json" }, body: ${JSON.stringify(JSON.stringify({ folder: soundFolder }))} }); }`);
await sleep(3000);
await window.evaluate("location.reload()");
await sleep(1000);
await until("the rows", `document.querySelectorAll("[role=option] [title]").length >= ${sounds.length}`);
for (let i = 0; i < sounds.length; i++) { await window.press("ArrowDown"); await sleep(250); }
execFileSync("powershell", [...script, "-AppId", app.pid, "-Place"], { stdio: "inherit" });
await sleep(1000);
await window.evaluate(`{
  window.dragLog = [];
  const note = (...what) => window.dragLog.push(Date.now() + " page " + what.join(" "));
  for (const type of ["pointerdown", "mousedown", "pointercancel", "mouseup", "dragstart", "dragend", "dragover", "drop", "blur", "scroll", "resize"])
    addEventListener(type, (event) => { if (type !== "dragover") note(type, event.clientX ?? "", event.clientY ?? "", event.defaultPrevented, event.target?.textContent?.slice(0, 30) ?? "window"); }, true);
  const tauri = window.__TAURI_INTERNALS__;
  const invoke = tauri.invoke;
  const wrapped = (command, args, options) => {
    if (!command.startsWith("plugin:drag")) return invoke(command, args, options);
    note("asks for the drag");
    const channel = args.onEvent, heard = channel.onmessage;
    channel.onmessage = (message) => { note("result", JSON.stringify(message)); heard(message); };
    const answer = invoke(command, args, options);
    answer.then(() => note("drag ended"), (error) => note("drag failed", JSON.stringify(error)));
    return answer;
  };
  try { tauri.invoke = wrapped; } catch {}
  if (tauri.invoke !== wrapped) try { Object.defineProperty(tauri, "invoke", { value: wrapped }); } catch (error) { note("cannot wrap", error); }
  new MutationObserver((changes) => { for (const { addedNodes, removedNodes } of changes) for (const [what, nodes] of [["added", addedNodes], ["removed", removedNodes]]) for (const node of nodes) note(what, node.nodeName, node.textContent?.slice(0, 40)); }).observe(document.body, { childList: true, subtree: true });
  note("wrapped", tauri.invoke === wrapped);
}`);
for (let turn = 0; turn < sounds.length; turn++) {
  const index = turn % sounds.length;
  const { x, y } = await window.evaluate(`(() => { const row = document.querySelectorAll("[role=option]")[${index}]; row.scrollIntoView({ block: "nearest" });
    const { left, top, height } = row.getBoundingClientRect(); return { x: Math.round(left + 40), y: Math.round(top + height / 2) }; })()`);
  await window.evaluate(`window.dragLog.length = 0`);
  try { execFileSync("powershell", [...script, "-AppId", app.pid, "-X", x, "-Y", y, "-DropLog", out], { stdio: "inherit" }); } catch (error) { console.log("DRAG script failed", error.message.slice(0, 200)); }
  const landed = existsSync(out) ? readFileSync(out, "utf8").replace("\ufeff", "").trim() : null;
  const log = [...(await window.evaluate("window.dragLog")), ...readFileSync(out + ".log", "utf8").trim().split("\n")].sort();
  const at = (what) => Number(log.find((line) => line.includes(what))?.split(" ")[0]);
  const late = log.some((line) => line.includes("nothing after a second"));
  gaps.push([at("asks for") - at("mouse down"), at("target enter") - at("asks for"), at("target written") - at("mouse up")]);
  if (landed !== sounds[index] || late) {
    failed++;
    console.log("DRAG page", await window.evaluate(`(() => { const list = document.querySelector("[role=listbox]"); const box = list.getBoundingClientRect(); return JSON.stringify({ top: box.top, bottom: box.bottom, scroll: list.scrollTop, all: list.scrollHeight, status: document.querySelector("[role=status]").innerText }); })()`), JSON.stringify({ x, y }));
    console.log(`DRAG FAILED cycle ${cycle}, ${Date.now() - started} ms after the start, row ${index} landed ${landed} late ${late}`);
    const zero = at("mouse down");
    for (const line of log) { const [time, ...rest] = line.split(" "); console.log("DRAG    ", Number(time) - zero, rest.join(" ")); }
  }
}
app.kill();
await sleep(4000);
}
const spread = (list) => { const sorted = list.filter((n) => !Number.isNaN(n)).sort((a, b) => a - b); return `median ${sorted[sorted.length >> 1]} most ${sorted.at(-1)}`; };
console.log(`DRAG ${gaps.length} drags in ${count} starts, ${failed} failed`);
console.log("DRAG ms from press to asking:", spread(gaps.map(([a]) => a)), "| from asking to the target:", spread(gaps.map(([, a]) => a)), "| from letting go to written:", spread(gaps.map(([, , a]) => a)));
process.exit();
