import { invoke, isTauri } from "@tauri-apps/api/core";
import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { setBackendUrl } from "./api/client";
import { App } from "./App";
import { SmallWindow } from "./SmallWindow";
import { translateMessage, useLanguage } from "./language";
import { NotOpened, Opening } from "./Screens";
import "./index.css";

const IS_SMALL = location.hash === "#small";

const element = document.getElementById("root");
if (!element) throw new Error("index.html has no #root element");
const root = createRoot(element);

function Window() {
  const language = useLanguage();
  useEffect(() => {
    document.documentElement.lang = language;
    // The small window follows the main one, which tells the menu next to the clock once.
    if (isTauri() && !IS_SMALL) {
      invoke("set_language", { language }).catch((error: unknown) => {
        console.warn("The menu next to the clock keeps its language:", error);
      });
    }
  }, [language]);
  return IS_SMALL ? <SmallWindow /> : <App />;
}

async function start() {
  if (isTauri()) {
    root.render(<Opening />);
    setBackendUrl(await invoke<string>("backend_url"));
  }
  root.render(
    <StrictMode>
      <Window />
    </StrictMode>,
  );
}

start().catch((error: unknown) => {
  root.render(<NotOpened error={translateMessage(String(error))} />);
});
