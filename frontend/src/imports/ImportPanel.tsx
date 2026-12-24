import { type SyntheticEvent, useState } from "react";
import { errorMessage, type Import, startImport, stopImport } from "../api/client";
import { FailureList } from "./FailureList";

interface Props {
  imports: Import[];
  running: boolean;
  onChange: () => Promise<void>;
}

const BUTTON = "rounded bg-neutral-700 px-3 py-1 hover:bg-neutral-600 disabled:opacity-50";

export function ImportPanel({ imports, running, onChange }: Props) {
  const [folder, setFolder] = useState("");
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<Import>) => {
    try {
      await action();
      setError(null);
    } catch (reason) {
      setError(errorMessage(reason));
    }
    await onChange();
  };

  const submit = (event: SyntheticEvent) => {
    event.preventDefault();
    // "Copy as path" in File Explorer puts quotes around the path.
    void run(() => startImport(folder.trim().replace(/^"(.*)"$/, "$1")));
  };

  return (
    <section aria-label="Folders" className="border-b border-neutral-700 px-4 py-3 text-sm">
      <form onSubmit={submit} className="flex gap-2">
        <input
          aria-label="Folder to import"
          placeholder="Full path of a folder, such as D:\Samples"
          value={folder}
          onChange={(event) => {
            setFolder(event.target.value);
          }}
          className="min-w-0 flex-1 rounded bg-neutral-800 px-3 py-1"
        />
        <button className={BUTTON} disabled={running || !folder.trim()}>
          Import
        </button>
      </form>
      {error && (
        <p role="alert" className="mt-2 text-red-400">
          {error}
        </p>
      )}
      <ul className="mt-2 max-h-48 overflow-y-auto">
        {imports.map((item) => (
          <li key={item.id} className="py-1">
            <div className="flex items-center gap-3">
              <span className="min-w-0 flex-1 truncate">{item.folder}</span>
              <span className="text-neutral-400">{describe(item)}</span>
              {item.status === "running" ? (
                <button className={BUTTON} onClick={() => void run(() => stopImport(item.id))}>
                  Stop
                </button>
              ) : (
                <button
                  className={BUTTON}
                  disabled={running}
                  onClick={() => void run(() => startImport(item.folder))}
                >
                  {item.status === "stopped" ? "Continue" : "Update"}
                </button>
              )}
            </div>
            {item.files_failed > 0 && item.status !== "running" && (
              <FailureList importId={item.id} count={item.files_failed} />
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function describe(item: Import): string {
  if (item.status === "failed") return item.error ?? "Failed";
  if (item.files_total === null) return "Looking for sounds…";
  const progress = `${String(item.files_done)} of ${String(item.files_total)} files`;
  return item.status === "stopped" ? `Stopped at ${progress}` : progress;
}
