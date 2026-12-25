import { useEffect, useState } from "react";
import { errorMessage } from "../api/client";
import { chooseFlStudioFolder, findFlStudioFolder } from "../collections/flStudioFolderChoice";
import { BUTTON, Setting } from "./Setting";

export function FlStudioFolderSetting() {
  const [folder, setFolder] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const show = (found: Promise<string | null>) => {
    found
      .then((path) => {
        setError(null);
        if (path !== null) setFolder(path);
      })
      .catch((reason: unknown) => {
        setError(errorMessage(reason));
      });
  };

  useEffect(() => {
    show(findFlStudioFolder());
  }, []);

  return (
    <Setting title="Folder for copied collections" detail={folder}>
      <button
        aria-label="Change the folder for copied collections"
        onClick={() => {
          show(chooseFlStudioFolder());
        }}
        className={BUTTON}
      >
        Change
      </button>
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </Setting>
  );
}
