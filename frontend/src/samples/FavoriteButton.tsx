import type { Sample } from "../api/client";
import { t } from "../language";

interface Props {
  sample: Sample;
  selected: boolean;
  onClick: () => void;
}

export function FavoriteButton({ sample, selected, onClick }: Props) {
  return (
    <button
      aria-label={t("Favorite {name}", { name: sample.filename })}
      aria-pressed={sample.is_favorite}
      // Tab reaches the heart of the selected sound, not one in every row.
      tabIndex={selected ? 0 : -1}
      onMouseDown={(event) => {
        // Pressing the heart does not play the sound.
        event.stopPropagation();
      }}
      onClick={onClick}
      className="grid h-8 place-items-center rounded-md hover:bg-selected"
    >
      <svg
        viewBox="0 0 20 18"
        className="h-4 w-4.5"
        fill={sample.is_favorite ? "#ff9bb3" : "none"}
        stroke={sample.is_favorite ? "#ff9bb3" : "#b9aec9"}
        strokeWidth="1.6"
        aria-hidden
      >
        <path d="M10 16.5C4 12.3 1.5 9.4 1.5 6A4.3 4.3 0 0 1 10 4.4 4.3 4.3 0 0 1 18.5 6c0 3.4-2.5 6.3-8.5 10.5z" />
      </svg>
    </button>
  );
}
