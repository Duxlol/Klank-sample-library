import { Channel, invoke, isTauri } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import { errorMessage } from "./api/client";

interface Offer {
  version: string;
  notes: string | null;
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
    <section aria-label="Update" className="px-3 text-sm text-soft">
      <button
        onClick={() => void install()}
        disabled={percent !== null}
        className="mb-1 block h-9 w-full rounded-lg bg-ink text-base font-semibold text-window"
      >
        {percent === null ? "Update available" : describe(percent)}
      </button>
      <p>
        {offer.tags_again
          ? `Version ${offer.version} tags all your sounds again, which can take hours. Your own corrections stay.`
          : `Version ${offer.version}. The app closes, updates and opens again.`}
      </p>
      {offer.notes && (
        <details>
          <summary className="cursor-pointer text-ink">What's new</summary>
          <p className="max-h-40 overflow-y-auto whitespace-pre-line">{offer.notes.trim()}</p>
        </details>
      )}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </section>
  );
}

function describe(percent: number): string {
  return percent < 100 ? `Downloading: ${String(percent)}%` : "Installing…";
}
