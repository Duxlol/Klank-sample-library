import { useState } from "react";
import { errorMessage, type Import, startImport, stopImport } from "../api/client";
import { FailureList } from "./FailureList";
import { FolderChooser } from "./FolderChooser";

interface Props {
  imports: Import[];
  running: boolean;
  onChange: () => Promise<void>;
}

const SMALL_BUTTON =
  "shrink-0 rounded-md bg-raised px-2 py-0.5 hover:bg-selected disabled:opacity-50";

export function ImportPanel({ imports, running, onChange }: Props) {
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<Import | null>) => {
    try {
      await action();
      setError(null);
    } catch (reason) {
      setError(errorMessage(reason));
    }
    await onChange();
  };

  const importChosen = async (choice: Promise<string | null>) => {
    const folder = await choice;
    return folder === null ? null : startImport(folder);
  };

  return (
    <section aria-label="Folders" className="flex min-h-0 flex-col gap-2 text-sm">
      <ul className="max-h-28 overflow-y-auto">
        {imports.map((item) => (
          <li key={item.id} className="px-3 py-1.5">
            <div className="flex items-center gap-2">
              <span className="min-w-0 flex-1 truncate" title={item.folder}>
                {folderName(item.folder)}
              </span>
              {item.status === "running" ? (
                <button
                  className={SMALL_BUTTON}
                  onClick={() => void run(() => stopImport(item.id))}
                >
                  Stop
                </button>
              ) : (
                <button
                  className={SMALL_BUTTON}
                  disabled={running}
                  onClick={() => void run(() => startImport(item.folder))}
                >
                  {item.status === "stopped" ? "Continue" : "Update"}
                </button>
              )}
            </div>
            <p className="text-dim">{describe(item)}</p>
            {item.files_failed > 0 && item.status !== "running" && (
              <FailureList importId={item.id} count={item.files_failed} />
            )}
          </li>
        ))}
      </ul>
      {error && (
        <p role="alert" className="px-3 text-red-400">
          {error}
        </p>
      )}
      <FolderChooser
        className="h-11 w-full rounded-xl bg-field text-base font-semibold hover:bg-raised disabled:opacity-50"
        disabled={running}
        onChoose={(choice) => void run(() => importChosen(choice))}
      />
    </section>
  );
}

function folderName(path: string): string {
  // A whole drive, such as "D:\\", has no name after its last separator.
  return path.split(/[\\/]/).findLast(Boolean) ?? path;
}

function describe(item: Import): string {
  if (item.status === "failed") return item.error ?? "Failed";
  if (item.files_total === null) return "Looking for sounds…";
  const progress = `${String(item.files_done)} of ${String(item.files_total)} files`;
  return item.status === "stopped" ? `Stopped at ${progress}` : progress;
}
