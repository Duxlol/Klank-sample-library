import { Glide } from "../Glide";
import { useState } from "react";
import { type Import, removeImport, startImport, stopImport } from "../api/client";
import { nameOf } from "../folders/paths";
import { BUTTON } from "../settings/Setting";
import { FailureList } from "./FailureList";
import { FolderChooser } from "./FolderChooser";
import { RemoveFolder } from "./RemoveFolder";
import { formatNumber, t, translateMessage } from "../language";

interface Props {
  imports: Import[];
  running: boolean;
  problem: string | null;
  onRun: (action: () => Promise<Import | null>) => Promise<void>;
}

/** The library's folders in the settings. */
export function ImportPanel({ imports, running, problem, onRun }: Props) {
  const [asking, setAsking] = useState<number | null>(null);
  const [removing, setRemoving] = useState(false);

  const remove = async (id: number) => {
    setRemoving(true);
    await onRun(async () => {
      await removeImport(id);
      return null;
    });
    setRemoving(false);
    setAsking(null);
  };

  return (
    <>
      <ul>
        {imports.map((item) => (
          <li key={item.id} className="border-b border-line">
            <div className="flex min-h-15 gap-4 py-2">
              <div className="min-w-0 flex-1">
                <p className="truncate" title={item.folder}>
                  {nameOf(item.folder)}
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
                  {t("Stop")}
                </button>
              ) : (
                <>
                  <button
                    className={BUTTON}
                    disabled={running || removing}
                    onClick={() => void onRun(() => startImport(item.folder))}
                  >
                    {item.status === "stopped" ? t("Continue") : t("Update")}
                  </button>
                  <button
                    className={BUTTON}
                    aria-expanded={asking === item.id}
                    disabled={running || removing}
                    onClick={() => {
                      setAsking(asking === item.id ? null : item.id);
                    }}
                  >
                    {t("Remove")}
                  </button>
                </>
              )}
            </div>
            <Glide as="fold">
              {asking === item.id && !running && (
                <RemoveFolder
                  item={item}
                  removing={removing}
                  onRemove={() => void remove(item.id)}
                  onKeep={() => {
                    setAsking(null);
                  }}
                />
              )}
            </Glide>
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
          label={t("Add a folder")}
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

function describe(item: Import): string {
  if (item.status === "failed") return item.error ? translateMessage(item.error) : t("Failed");
  if (item.files_total === null) return t("Looking for sounds…");
  const numbers = { done: formatNumber(item.files_done), total: formatNumber(item.files_total) };
  return item.status === "stopped"
    ? t("Stopped at {done} of {total} files", numbers)
    : t("{done} of {total} files", numbers);
}
