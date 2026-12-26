import { useState } from "react";
import { errorMessage, removeMissingSample, type Sample } from "../api/client";
import { t } from "../language";

interface Props {
  sample: Sample;
  onRemoved: () => void;
}

const BUTTON = "h-9 rounded-lg px-3 whitespace-nowrap";

/** Takes the place of the player for a selected sound whose file is gone. */
export function MissingSound({ sample, onRemoved }: Props) {
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const remove = async () => {
    try {
      await removeMissingSample(sample.id);
      onRemoved();
    } catch (reason) {
      setError(errorMessage(reason));
    }
  };

  return (
    <footer
      aria-label={t("Selected sound")}
      className="flex shrink-0 flex-col items-start gap-2 bg-bar px-5 py-3.5 text-sm text-soft"
    >
      <h2 className="max-w-full truncate text-xl font-bold text-ink">
        {t("{name} is missing", { name: sample.filename })}
      </h2>
      <p className="max-w-full break-words">
        {t("Last seen at {path}. Its tags, favorites and collections are kept.", {
          path: sample.filepath ?? "",
        })}
      </p>
      {asking ? (
        <div className="flex flex-wrap items-center gap-2">
          <p>{t("Take it off this list, with its tags? The app never deletes your files.")}</p>
          <button
            onClick={() => void remove()}
            className={`${BUTTON} bg-ink font-semibold text-window`}
          >
            {t("Remove it")}
          </button>
          <button
            onClick={() => {
              setAsking(false);
            }}
            className={`${BUTTON} bg-raised text-ink hover:bg-selected`}
          >
            {t("Keep it")}
          </button>
        </div>
      ) : (
        <button
          onClick={() => {
            setAsking(true);
          }}
          className={`${BUTTON} bg-raised text-ink hover:bg-selected`}
        >
          {t("Remove from library")}
        </button>
      )}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </footer>
  );
}
