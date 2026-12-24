import { invoke, isTauri } from "@tauri-apps/api/core";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { setBackendUrl } from "./api/client";
import { App } from "./App";
import { SmallWindow } from "./SmallWindow";
import { NotOpened, Opening } from "./Screens";
import "./index.css";

const element = document.getElementById("root");
if (!element) throw new Error("index.html has no #root element");
const root = createRoot(element);

async function start() {
  if (isTauri()) {
    root.render(<Opening />);
    setBackendUrl(await invoke<string>("backend_url"));
  }
  root.render(<StrictMode>{location.hash === "#small" ? <SmallWindow /> : <App />}</StrictMode>);
}

start().catch((error: unknown) => {
  root.render(<NotOpened error={String(error)} />);
});
