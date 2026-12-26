import { getVersion } from "@tauri-apps/api/app";
import { invoke } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { BUTTON, Setting } from "./Setting";
import { WhatChanged } from "./WhatChanged";
import { t } from "../language";

/** Shows the app's version. An update is offered in the sidebar, so that it can be seen anywhere. */
export function VersionSetting({ onUpdateFound }: { onUpdateFound: () => void }) {
  const [version, setVersion] = useState("");
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState<string | null>(null);

  useEffect(() => {
    getVersion()
      .then(setVersion)
      .catch((reason: unknown) => {
        setResult(errorMessage(reason));
      });
  }, []);

  const check = async () => {
    setChecking(true);
    try {
      const offer = await invoke<{ version: string } | null>("find_update");
      setResult(
        offer
          ? t("Version {version} is out. Install it on the left.", { version: offer.version })
          : t("You have the newest version."),
      );
      if (offer) onUpdateFound();
    } catch (reason) {
      setResult(errorMessage(reason));
    } finally {
      setChecking(false);
    }
  };

  return (
    <Setting title={t("Version {version}", { version })} detail={result}>
      <div className="flex gap-2">
        <WhatChanged />
        <button disabled={checking} onClick={() => void check()} className={BUTTON}>
          {checking ? t("Checking…") : t("Check for updates")}
        </button>
      </div>
    </Setting>
  );
}
