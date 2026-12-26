import { isTauri } from "@tauri-apps/api/core";
import { open } from "@tauri-apps/plugin-dialog";
import { type SyntheticEvent, useState } from "react";
import { t } from "../language";

interface Props {
  label: string;
  className: string;
  disabled: boolean;
  /** Gets the chosen folder, or null when the choice was cancelled. */
  onChoose: (folder: Promise<string | null>) => void;
}

/** A Windows folder window in the desktop app. A browser cannot give us a folder's path. */
export function FolderChooser({ label, className, disabled, onChoose }: Props) {
  const [path, setPath] = useState("");

  if (isTauri()) {
    return (
      <button
        className={className}
        disabled={disabled}
        onClick={() => {
          onChoose(open({ directory: true, title: t("Choose a folder of sounds") }));
        }}
      >
        {label}
      </button>
    );
  }

  const submit = (event: SyntheticEvent) => {
    event.preventDefault();
    // "Copy as path" in File Explorer puts quotes around the path.
    onChoose(Promise.resolve(path.trim().replace(/^"(.*)"$/, "$1")));
  };
  return (
    <form onSubmit={submit} className="flex flex-col gap-2">
      <input
        aria-label={t("Folder to import")}
        placeholder="D:\Samples"
        value={path}
        onChange={(event) => {
          setPath(event.target.value);
        }}
        className="rounded-lg bg-field px-3 py-2 placeholder:text-dim"
      />
      <button className={className} disabled={disabled || !path.trim()}>
        {t("Add")}
      </button>
    </form>
  );
}
