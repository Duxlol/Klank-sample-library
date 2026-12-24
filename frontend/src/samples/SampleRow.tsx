import { isTauri } from "@tauri-apps/api/core";
import type { Sample } from "../api/client";
import { kindColor } from "./kinds";
import { Playhead } from "./Playhead";
import { percent, timePosition } from "./timeScale";
import { Waveform } from "./Waveform";

interface Props {
  sample: Sample | undefined;
  selected: boolean;
  progress: () => number;
  onSelect: () => void;
  onDrag: () => void;
  onFavorite: () => void;
}

// In a narrow window the name needs the space more than the waveform.
export const COLUMNS =
  "grid grid-cols-[6.5rem_minmax(0,2fr)_minmax(0,3fr)_3rem_3.5rem_1.5rem] max-[900px]:grid-cols-[6.5rem_minmax(0,1fr)_3rem_3rem_3.5rem_1.5rem] items-center gap-3 px-5";

export function SampleRow({ sample, selected, progress, onSelect, onDrag, onFavorite }: Props) {
  if (!sample) return <div className="h-full border-b border-line" />;
  const color = kindColor(sample.category);
  return (
    <div
      role="option"
      aria-selected={selected}
      onMouseDown={onSelect}
      draggable={isTauri() && !sample.is_missing}
      onDragStart={(event) => {
        // The browser's own drag cannot carry a real file.
        event.preventDefault();
        onDrag();
      }}
      className={`${COLUMNS} h-full border-b border-line ${
        selected ? "bg-selected" : "hover:bg-raised"
      } ${sample.is_missing ? "opacity-50" : ""}`}
    >
      {sample.category ? (
        <span
          className="truncate rounded-md px-2.5 py-1 text-sm font-semibold text-window"
          style={{ backgroundColor: color }}
        >
          {sample.sub_category ?? sample.category}
          {sample.category_unsure && "?"}
        </span>
      ) : (
        <span />
      )}
      <span className="truncate font-semibold" title={sample.filepath}>
        {sample.filename}
      </span>
      {sample.is_missing ? (
        <span className="text-xs">File missing</span>
      ) : (
        <div className="relative h-8" style={{ width: percent(timePosition(sample.duration_ms)) }}>
          <Waveform sampleId={sample.id} color={color} />
          {selected && <Playhead progress={progress} />}
        </div>
      )}
      <span className="text-right text-sm text-soft tabular-nums">
        {formatBpm(sample.bpm)}
        {sample.bpm_unsure && "?"}
      </span>
      <span className="text-sm text-soft">
        {sample.key && shortKey(sample.key)}
        {sample.key_unsure && "?"}
      </span>
      <button
        aria-label={`Favorite ${sample.filename}`}
        aria-pressed={sample.is_favorite}
        // Tab reaches the heart of the selected sound, not one in every row.
        tabIndex={selected ? 0 : -1}
        onMouseDown={(event) => {
          // Pressing the heart does not play the sound.
          event.stopPropagation();
        }}
        onClick={onFavorite}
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
    </div>
  );
}

function formatBpm(bpm: number | null): string {
  return bpm === null ? "" : String(Math.round(bpm * 10) / 10);
}

function shortKey(key: string): string {
  return key.replace("minor", "min").replace("major", "maj");
}
