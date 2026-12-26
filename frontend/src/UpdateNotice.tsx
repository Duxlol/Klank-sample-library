import { Channel, invoke, isTauri } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import { errorMessage } from "./api/client";
import { t } from "./language";

interface Offer {
  version: string;
  tags_again: boolean;
}

/** Offers a newer version of the app, if there is one. Looks again when `checks` changes. */
export function UpdateNotice({ checks = 0 }: { checks?: number }) {
  const [offer, setOffer] = useState<Offer | null>(null);
  const [percent, setPercent] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isTauri()) return;
    invoke<Offer | null>("find_update")
      .then(setOffer)
      .catch((reason: unknown) => {
        // Usually the PC is offline, which is no reason to bother anyone.
        console.warn("Could not look for updates:", reason);
      });
  }, [checks]);

  if (!offer) return null;

  const install = async () => {
    setError(null);
    setPercent(0);
    try {
      // When this works, the app closes and the new version opens.
      await invoke("install_update", { progress: new Channel<number>(setPercent) });
    } catch (reason) {
      setError(errorMessage(reason));
      setPercent(null);
    }
  };

  return (
    <section aria-label={t("Update")} className="text-sm text-soft">
      <button
        onClick={() => void install()}
        disabled={percent !== null}
        className="mb-1 block h-9 w-full rounded-lg bg-ink text-base font-semibold text-window"
      >
        {percent === null ? t("Update available") : describe(percent)}
      </button>
      <p className="px-3">
        {offer.tags_again
          ? t(
              "Version {version} updates the tags of all your sounds, which can take a while. Your own corrections stay.",
              { version: offer.version },
            )
          : t("Version {version}. The app closes, updates and opens again.", {
              version: offer.version,
            })}
      </p>
      {error && (
        <p role="alert" className="px-3 text-red-400">
          {error}
        </p>
      )}
    </section>
  );
}

function describe(percent: number): string {
  return percent < 100 ? t("Downloading: {percent}%", { percent }) : t("Installing…");
}
