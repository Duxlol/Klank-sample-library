import { isTauri } from "@tauri-apps/api/core";
import type { Sample } from "../api/client";
import { ClickableWaveform } from "./ClickableWaveform";
import { FavoriteButton } from "./FavoriteButton";
import { kindColor } from "./kinds";
import { formatBpm, type RowProps } from "./SampleRow";
import { formatDuration, percent, timePosition } from "./timeScale";

/** A sound in the small window, on two lines. */
export function SmallRow({ sample, selected, progress, onSelect, onDrag, onFavorite }: RowProps) {
  if (!sample) return <div className="h-full border-b border-line" />;
  const color = kindColor(sample.category);
  return (
    <div
      role="option"
      aria-selected={selected}
      onMouseDown={() => {
        onSelect();
      }}
      draggable={isTauri() && !sample.is_missing}
      onDragStart={(event) => {
        // The browser's own drag cannot carry a real file.
        event.preventDefault();
        onDrag();
      }}
      className={`grid h-full grid-cols-[4.625rem_minmax(0,1fr)_5.25rem_1.75rem] items-center gap-2.5 border-b border-line pr-2 ${
        selected ? "bg-selected" : "hover:bg-raised"
      } ${sample.is_missing ? "opacity-50" : ""}`}
    >
      <span
        className="truncate px-2 text-xs leading-[47px] font-semibold text-window"
        style={sample.category ? { backgroundColor: color } : undefined}
      >
        {sample.sub_category ?? sample.category}
        {sample.category_unsure && "?"}
      </span>
      <div className="min-w-0">
        <p className="truncate font-semibold" title={sample.filepath}>
          {sample.filename}
        </p>
        <p className="truncate text-xs text-soft">{facts(sample)}</p>
      </div>
      {sample.is_missing ? (
        <span />
      ) : (
        <div className="relative h-7" style={{ width: percent(timePosition(sample.duration_ms)) }}>
          <ClickableWaveform
            sampleId={sample.id}
            color={color}
            progress={selected ? progress : undefined}
            onPlayFrom={onSelect}
          />
        </div>
      )}
      <FavoriteButton sample={sample} selected={selected} onClick={onFavorite} />
    </div>
  );
}

/** Such as "10.43 s · 92 BPM · Am". */
function facts(sample: Sample): string {
  const facts = [sample.is_missing ? "File missing" : formatDuration(sample.duration_ms)];
  if (sample.bpm) facts.push(`${formatBpm(sample.bpm)}${sample.bpm_unsure ? "?" : ""} BPM`);
  if (sample.key) {
    const key = sample.key.replace(" minor", "m").replace(" major", "");
    facts.push(key + (sample.key_unsure ? "?" : ""));
  }
  return facts.join(" · ");
}
