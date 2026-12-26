import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { connect } from "./window.mjs";
const folder = process.argv[2];
const sounds = path.join(process.env.RUNNER_TEMP, "tones"); mkdirSync(sounds);
for (const [name, seconds, hz] of [["a long", 8, 220], ["b long", 9, 330], ["c short", 1, 440], ["d short", 2, 550]]) {
  const n = 44100 * seconds, b = Buffer.alloc(44 + n * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n * 2, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(44100, 24); b.writeUInt32LE(88200, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write("data", 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(9000 * Math.sin((2 * Math.PI * hz * i) / 44100)), 44 + i * 2);
  writeFileSync(path.join(sounds, name + ".wav"), b);
}
const app = spawn(path.join(folder, "Klank.exe"), { stdio: "ignore" });
const main = await connect();
await sleep(8000);
const origin = await main.evaluate(`new URL(performance.getEntriesByType("resource").find(({ name }) => name.includes("/api/")).name).origin`);
await main.evaluate(`{ fetch("${origin}/api/imports", { method: "POST", headers: { "Content-Type": "application/json" }, body: ${JSON.stringify(JSON.stringify({ folder: sounds }))} }); }`);
await sleep(6000);

const ps = (...args) => execFileSync("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(import.meta.dirname, "click.ps1"), ...args.map(String)], { stdio: "inherit" });
for (const id of [1, 2, 3, 4]) console.log("TWO loop", id, await main.evaluate(`fetch("${origin}/api/samples/${id}", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sample_type: "loop" }) }).then((r) => { window.status = r.status; }); 1`));
await sleep(1500);
await main.evaluate("location.reload()"); await sleep(4000);
const hook = `if (!window.log) { window.log = []; window.t0 = performance.now(); const note = (x) => log.push(Math.round(performance.now()) + " " + x);
  const { pause, play } = HTMLMediaElement.prototype;
  HTMLMediaElement.prototype.pause = function () { note("pause() from " + new Error().stack.split("\\n").slice(2, 6).map((l) => l.trim().slice(0, 90)).join(" < ")); return pause.call(this); };
  HTMLMediaElement.prototype.play = function () { if (window.t !== this) { window.t = this; for (const type of ["play", "pause", "ended", "waiting", "stalled", "error", "suspend", "emptied", "ratechange", "volumechange"]) this.addEventListener(type, () => note(type + "@" + this.currentTime.toFixed(2))); } note("play()"); return play.call(this); };
  for (const type of ["focus", "blur", "storage"]) addEventListener(type, () => note(type));
  document.addEventListener("visibilitychange", () => note(document.visibilityState));
  addEventListener("keydown", (e) => note("key " + e.key), true); addEventListener("mousedown", () => note("mousedown"), true);
  addEventListener("mousemove", (e) => { window.offset = [e.screenX - e.clientX, e.screenY - e.clientY]; }, true); }`;
await main.evaluate(hook);
const state = (w) => w.evaluate(`JSON.stringify(window.t ? { paused: t.paused, loop: t.loop, at: +t.currentTime.toFixed(2), of: t.duration, vol: +t.volume.toFixed(2), src: t.src.slice(-8), ready: t.readyState } : "nothing")`);
const logs = async (w) => (await w.evaluate(`JSON.stringify(log.splice(0))`));
const click = async (w, find) => {
  const [sx, sy] = await w.evaluate("[screenX, screenY]"); 
  ps("-X", sx + 200, "-Y", sy + 250); await sleep(300);
  const offset = await w.evaluate("window.offset ?? null");
  if (!offset) { console.log("TWO the mouse did not reach the window", sx, sy); return; }
  const [x, y] = await w.evaluate(`(() => { const r = (${find}).getBoundingClientRect(); return [Math.round(r.left + Math.min(60, r.width / 2)), Math.round(r.top + r.height / 2)]; })()`);
  ps("-X", offset[0] + x, "-Y", offset[1] + y, "-Press");
};
const row = (i) => `document.querySelectorAll("[role=option]")[${i}]`;
await sleep(45000);
await click(main, row(0)); await sleep(2500);
console.log("TWO main alone", await state(main), await logs(main));
if (process.argv[3] === "button") await click(main, `[...document.querySelectorAll("button")].find((b) => b.innerText === "Small window")`);
else ps("-Keys", "^+ ");
const small = await connect({ small: true }); await sleep(2000); await small.evaluate(hook);
await small.evaluate(`window.__TAURI_INTERNALS__.invoke("plugin:window|set_position", { label: "small", value: { Physical: { x: 620, y: 20 } } }); 1`); await sleep(700);
await main.evaluate(`window.__TAURI_INTERNALS__.invoke("plugin:window|set_position", { label: "main", value: { Physical: { x: 0, y: 0 } } }); 1`); await sleep(700);
console.log("TWO small opened, main:", await state(main), await logs(main));
for (const i of [1, 0, 2, 3]) {
  if (await main.evaluate("t.paused")) { await click(main, row(0)); await sleep(2500); console.log("TWO main started again", await state(main)); }
  await logs(small); await logs(main);
  await click(small, row(i));
  for (const wait of [400, 1500, 5000, 5000]) { await sleep(wait); console.log("TWO small row", i, "| main", await state(main), "| small", await state(small)); }
  console.log("TWO   main log", await logs(main)); console.log("TWO   small log", await logs(small));
}
await logs(main);
console.log("TWO hide the small window until it sleeps"); if (!(await small.evaluate("document.hasFocus()"))) await click(small, row(0)); ps("-Keys", "^+ "); await sleep(1000);
await click(main, row(1)); await sleep(40000); console.log("TWO main while small sleeps", await state(main), await logs(main));
ps("-Keys", "^+ "); await sleep(3000); console.log("TWO small woke | main", await state(main), await logs(main));
await click(small, row(2)); for (const wait of [500, 2000, 5000, 5000]) { await sleep(wait); console.log("TWO second time | main", await state(main), "| small", await state(small)); }
console.log("TWO   main log", await logs(main));
await click(main, row(1)); await sleep(2500); await logs(main); ps("-Keys", "^+ "); await sleep(1000); ps("-Keys", "{DOWN}"); await sleep(1500);
console.log("TWO by keys | main", await state(main), await logs(main), "| small", await state(small), await logs(small));
app.kill(); process.exit();
