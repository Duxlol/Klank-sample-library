import { type Import, startImport, stopImport } from "../api/client";
import { BUTTON } from "../settings/Setting";
import { FailureList } from "./FailureList";
import { FolderChooser } from "./FolderChooser";

interface Props {
  imports: Import[];
  running: boolean;
  problem: string | null;
  onRun: (action: () => Promise<Import | null>) => Promise<void>;
}

/** The library's folders in the settings. */
export function ImportPanel({ imports, running, problem, onRun }: Props) {
  return (
    <>
      <ul>
        {imports.map((item) => (
          <li key={item.id} className="flex min-h-15 gap-4 border-b border-line py-2">
            <div className="min-w-0 flex-1">
              <p className="truncate" title={item.folder}>
                {folderName(item.folder)}
              </p>
              <p className="text-sm break-words text-dim">
                {item.folder} · <span>{describe(item)}</span>
              </p>
              {item.files_failed > 0 && item.status !== "running" && (
                <FailureList importId={item.id} count={item.files_failed} />
              )}
            </div>
            {item.status === "running" ? (
              <button className={BUTTON} onClick={() => void onRun(() => stopImport(item.id))}>
                Stop
              </button>
            ) : (
              <button
                className={BUTTON}
                disabled={running}
                onClick={() => void onRun(() => startImport(item.folder))}
              >
                {item.status === "stopped" ? "Continue" : "Update"}
              </button>
            )}
          </li>
        ))}
      </ul>
      {problem && (
        <p role="alert" className="pt-2 text-red-400">
          {problem}
        </p>
      )}
      <div className="pt-3">
        <FolderChooser
          label="Add a folder"
          className={BUTTON}
          disabled={running}
          onChoose={(choice) => void onRun(() => startChosen(choice))}
        />
      </div>
    </>
  );
}

/** Imports the chosen folder. The choice is null when it was cancelled. */
export async function startChosen(choice: Promise<string | null>): Promise<Import | null> {
  const folder = await choice;
  return folder === null ? null : startImport(folder);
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
