import { invoke } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import {
  type Collection,
  type CopyReport,
  copyToFlStudioFolder,
  errorMessage,
} from "../api/client";
import { chooseFlStudioFolder, findFlStudioFolder } from "./flStudioFolderChoice";
import { formatNumber, plural, t, translateMessage } from "../language";

const BUTTON = "h-9 rounded-lg bg-raised px-3 whitespace-nowrap hover:bg-selected";

/** Copies a collection into a normal folder that FL Studio's Browser can show. */
export function FlStudioFolder({ collection }: { collection: Collection }) {
  const [folder, setFolder] = useState<string | null>(null);
  const [copying, setCopying] = useState(false);
  const [report, setReport] = useState<CopyReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const attempt = (action: () => Promise<void>) => {
    setError(null);
    action().catch((reason: unknown) => {
      setError(errorMessage(reason));
    });
  };

  useEffect(() => {
    findFlStudioFolder()
      .then(setFolder)
      .catch((reason: unknown) => {
        setError(errorMessage(reason));
      });
  }, []);

  const copy = async (target: string) => {
    setReport(null);
    setCopying(true);
    try {
      setReport(await copyToFlStudioFolder(collection.id, target));
    } finally {
      setCopying(false);
    }
  };

  const chooseAnother = async () => {
    const chosen = await chooseFlStudioFolder();
    if (chosen === null) return;
    setReport(null);
    setFolder(chosen);
  };

  return (
    <section
      aria-label={t("Copy to a folder")}
      className="flex flex-col gap-2 rounded-xl bg-bar p-4 text-soft"
    >
      {folder && (
        <>
          <p>
            {t("Copies the sounds to")} <strong className="break-all text-ink">{folder}</strong>
            {t(". The originals stay where they are.")}
          </p>
          <div className="flex flex-wrap gap-2 text-ink">
            <button
              disabled={copying}
              onClick={() => {
                attempt(() => copy(folder));
              }}
              className="h-9 rounded-lg bg-ink px-3 font-semibold text-window disabled:opacity-50"
            >
              {copying ? t("Copying…") : t("Copy")}
            </button>
            <button
              disabled={copying}
              onClick={() => {
                attempt(chooseAnother);
              }}
              className={`${BUTTON} disabled:opacity-50`}
            >
              {t("Use another folder")}
            </button>
            {report && (
              <button
                onClick={() => {
                  attempt(() => invoke("show_folder", { path: folder }));
                }}
                className={BUTTON}
              >
                {t("Open folder")}
              </button>
            )}
          </div>
        </>
      )}
      {report && (
        <>
          <p role="status" className="text-ink">
            {describe(report)}
          </p>
          {report.failed.length > 0 && (
            <ul className="max-h-24 overflow-y-auto">
              {report.failed.map(({ filename, error }, index) => (
                <li key={index}>
                  {filename}: {translateMessage(error)}
                </li>
              ))}
            </ul>
          )}
          <p>
            {t(
              "In FL Studio, only once: press Open folder, and drag the selected folder onto the Browser. You can also add it under Options > File settings > Browser extra search folders. Keep the folder where it is, because your projects use its sounds.",
            )}
          </p>
        </>
      )}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </section>
  );
}

function describe({ copied, already_there, failed }: CopyReport): string {
  const parts = [plural(copied, "1 sound copied", "{count} sounds copied")];
  if (already_there > 0)
    parts.push(t("{count} already there", { count: formatNumber(already_there) }));
  if (failed.length > 0)
    parts.push(t("{count} could not be copied", { count: formatNumber(failed.length) }));
  return `${parts.join(", ")}.`;
}
