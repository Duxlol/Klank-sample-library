// Steps that several checks of the app share.
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";

export function check(what, passed) {
  if (!passed) throw new Error(`Not true: ${what}`);
  console.log("ok:", what);
}

export async function waitFor(what, done, seconds = 60) {
  const deadline = Date.now() + seconds * 1000;
  while (Date.now() < deadline) {
    if (await done()) return;
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${what}`);
}

/** Makes a library in the new folder "data", without opening the app's window. */
export async function importSounds(backend, data, soundFolder) {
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
