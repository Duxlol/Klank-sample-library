import { useState } from "react";
import { errorMessage, removeMissingSample, type Sample } from "../api/client";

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
      aria-label="Selected sound"
      className="flex shrink-0 flex-col items-start gap-2 bg-bar px-5 py-3.5 text-sm text-soft"
    >
      <h2 className="max-w-full truncate text-xl font-bold text-ink">
        {sample.filename} is missing
      </h2>
      <p className="max-w-full break-words">
        Last seen at {sample.filepath}. Its tags, favorites and collections are kept.
      </p>
      {asking ? (
        <div className="flex flex-wrap items-center gap-2">
          <p>Take it off this list, with its tags? The app never deletes your files.</p>
          <button
            onClick={() => void remove()}
            className={`${BUTTON} bg-ink font-semibold text-window`}
          >
            Remove it
          </button>
          <button
            onClick={() => {
              setAsking(false);
            }}
            className={`${BUTTON} bg-raised text-ink hover:bg-selected`}
          >
            Keep it
          </button>
        </div>
      ) : (
        <button
          onClick={() => {
            setAsking(true);
          }}
          className={`${BUTTON} bg-raised text-ink hover:bg-selected`}
        >
          Remove from library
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
