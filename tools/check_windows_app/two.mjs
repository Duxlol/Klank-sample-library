import { spawn } from "node:child_process";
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
await main.evaluate(`{ window.__TAURI_INTERNALS__.invoke("show_small_window"); }`);
const small = await connect({ small: true });
await sleep(3000);
console.log("TWO", await main.evaluate("navigator.userAgent"));
const start = (w, id, loop) => w.evaluate(`{ window.t?.pause(); window.log = []; const t = window.t = new Audio("${origin}/api/samples/${id}/audio"); t.loop = ${loop}; t.onpause = () => log.push("pause@" + t.currentTime.toFixed(2)); t.onplay = () => log.push("play"); t.play().catch((e) => log.push(String(e))); }`);
const state = (w) => w.evaluate(`JSON.stringify([t.paused, t.duration, +t.currentTime.toFixed(2), t.volume, log])`);
for (const [a, b] of [[1, 2], [1, 3], [3, 2], [3, 4]]) {
  await small.evaluate("window.t?.pause()");
  await start(main, a, true); await sleep(3000);
  const before = await state(main);
  await start(small, b, false); await sleep(1500);
  console.log("TWO main", a, "small", b, "| before", before, "| after", await state(main), "small", await state(small));
  await sleep(3000);
  console.log("TWO    3 s later main", await state(main), "small", await state(small));
}
await start(small, 1, true); await sleep(2000); await start(main, 2, false); await sleep(1500);
console.log("TWO reversed: small", await state(small), "main", await state(main));
app.kill(); process.exit();
