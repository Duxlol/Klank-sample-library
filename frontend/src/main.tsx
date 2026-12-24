import { invoke, isTauri } from "@tauri-apps/api/core";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { setBackendUrl } from "./api/client";
import { App } from "./App";
import "./index.css";

const element = document.getElementById("root");
if (!element) throw new Error("index.html has no #root element");
const root = createRoot(element);

async function start() {
  if (isTauri()) {
    root.render(<p className="p-4 text-neutral-400">Starting…</p>);
    setBackendUrl(await invoke<string>("backend_url"));
  }
  root.render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}

start().catch((error: unknown) => {
  root.render(<p className="p-4 text-red-400">The app could not start: {String(error)}</p>);
});
