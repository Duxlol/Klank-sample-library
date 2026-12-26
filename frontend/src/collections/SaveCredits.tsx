import { open } from "@tauri-apps/plugin-dialog";
import { useState } from "react";
import {
  ApiError,
  type Collection,
  errorMessage,
  type SavedCredits,
  saveCredits,
} from "../api/client";
import { plural, t } from "../language";

const BUTTON =
  "h-9 self-start rounded-lg bg-ink px-3 font-semibold text-window disabled:opacity-50";

/** Saves who to credit for a collection's sounds into a folder of your choice. */
export function SaveCredits({ collection }: { collection: Collection }) {
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<SavedCredits | null>(null);
  /** The folder that already has credits for this collection. */
  const [taken, setTaken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const save = async (folder: string, replace: boolean) => {
    setSaving(true);
    setSaved(null);
    setTaken(null);
    setError(null);
    try {
      setSaved(await saveCredits(collection.id, folder, replace));
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) setTaken(folder);
      else setError(errorMessage(reason));
    }
    setSaving(false);
  };

  const choose = async () => {
    const folder = await open({ directory: true, title: t("Choose where to save the credits") });
    if (folder !== null) await save(folder, false);
  };

  return (
    <section
      aria-label={t("Save credits")}
      className="flex flex-col gap-2 rounded-xl bg-bar p-4 text-soft"
    >
      <p>
        {t(
          "Saves a text file to paste from, and an Excel file that links each file name to its author.",
        )}
      </p>
      <button
        disabled={saving}
        onClick={() => {
          choose().catch((reason: unknown) => {
            setError(errorMessage(reason));
          });
        }}
        className={BUTTON}
      >
        {saving ? t("Saving…") : t("Choose a folder")}
      </button>
      {taken && (
        <>
          <p role="alert" className="text-ink">
            <span className="break-all">{taken}</span>{" "}
            {t("already has credits for this collection.")}
          </p>
          <button onClick={() => void save(taken, true)} className={BUTTON}>
            {t("Replace them")}
          </button>
        </>
      )}
      {saved && (
        <p role="status" className="break-all text-ink">
          {t("Saved {text} and {excel}.", { text: saved.text_file, excel: saved.excel_file })}{" "}
          {describeChecks(saved.sounds_to_check)}
        </p>
      )}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </section>
  );
}

function describeChecks(count: number): string {
  if (count === 0) return "";
  return plural(
    count,
    "1 sound has an unknown or limited license. Check the end of the text file before you release anything.",
    "{count} sounds have an unknown or limited license. Check the end of the text file before you release anything.",
  );
}
