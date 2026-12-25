import { invoke } from "@tauri-apps/api/core";
import { documentDir, join } from "@tauri-apps/api/path";
import { open } from "@tauri-apps/plugin-dialog";
import { useEffect, useState } from "react";
import {
  type Collection,
  type CopyReport,
  copyToFlStudioFolder,
  errorMessage,
  fetchFlStudioFolder,
} from "../api/client";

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
    findFolder()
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
    const chosen = await open({ directory: true, title: "Choose a folder for FL Studio" });
    if (chosen === null) return;
    setReport(null);
    setFolder(chosen);
  };

  return (
    <section
      aria-label="Copy to FL Studio folder"
      className="flex flex-col gap-2 rounded-xl bg-bar p-4 text-soft"
    >
      {folder && (
        <>
          <p>
            Copies the sounds to <strong className="break-all text-ink">{folder}</strong>. The
            originals stay where they are.
          </p>
          <div className="flex flex-wrap gap-2 text-ink">
            <button
              disabled={copying}
              onClick={() => {
                attempt(() => copy(folder));
              }}
              className="h-9 rounded-lg bg-ink px-3 font-semibold text-window disabled:opacity-50"
            >
              {copying ? "Copying…" : "Copy"}
            </button>
            <button
              disabled={copying}
              onClick={() => {
                attempt(chooseAnother);
              }}
              className={`${BUTTON} disabled:opacity-50`}
            >
              Use another folder
            </button>
            {report && (
              <button
                onClick={() => {
                  attempt(() => invoke("show_folder", { path: folder }));
                }}
                className={BUTTON}
              >
                Open folder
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
                  {filename}: {error}
                </li>
              ))}
            </ul>
          )}
          <p>
            Only once: press Open folder, and drag the selected folder onto the Browser in FL
            Studio. You can also add it in FL Studio under Options &gt; File settings &gt; Browser
            extra search folders. Keep the folder where it is, because your projects use its sounds.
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

async function findFolder(): Promise<string> {
  return (await fetchFlStudioFolder()) ?? (await join(await documentDir(), "Sample Library"));
}

function describe({ copied, already_there, failed }: CopyReport): string {
  const parts = [`${countSounds(copied)} copied`];
  if (already_there > 0) parts.push(`${already_there.toLocaleString("en")} already there`);
  if (failed.length > 0) parts.push(`${failed.length.toLocaleString("en")} could not be copied`);
  return `${parts.join(", ")}.`;
}

function countSounds(count: number): string {
  return count === 1 ? "1 sound" : `${count.toLocaleString("en")} sounds`;
}
