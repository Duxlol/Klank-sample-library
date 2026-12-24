import { isTauri } from "@tauri-apps/api/core";
import { open } from "@tauri-apps/plugin-dialog";
import { type SyntheticEvent, useState } from "react";

interface Props {
  className: string;
  disabled: boolean;
  /** Gets the chosen folder, or null when the choice was cancelled. */
  onChoose: (folder: Promise<string | null>) => void;
}

/** A Windows folder window in the desktop app. A browser cannot give us a folder's path. */
export function FolderChooser({ className, disabled, onChoose }: Props) {
  const [path, setPath] = useState("");

  if (isTauri()) {
    return (
      <button
        className={className}
        disabled={disabled}
        onClick={() => {
          onChoose(open({ directory: true, title: "Choose a folder of sounds" }));
        }}
      >
        Import a folder…
      </button>
    );
  }

  const submit = (event: SyntheticEvent) => {
    event.preventDefault();
    // "Copy as path" in File Explorer puts quotes around the path.
    onChoose(Promise.resolve(path.trim().replace(/^"(.*)"$/, "$1")));
  };
  return (
    <form onSubmit={submit} className="flex gap-2">
      <input
        aria-label="Folder to import"
        placeholder="Full path of a folder, such as D:\Samples"
        value={path}
        onChange={(event) => {
          setPath(event.target.value);
        }}
        className="min-w-0 flex-1 rounded bg-neutral-800 px-3 py-1"
      />
      <button className={className} disabled={disabled || !path.trim()}>
        Import
      </button>
    </form>
  );
}
