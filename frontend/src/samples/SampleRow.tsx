import { isTauri } from "@tauri-apps/api/core";
import type { Sample } from "../api/client";
import { kindColor } from "./kinds";
import { Playhead } from "./Playhead";
import { Waveform } from "./Waveform";

interface Props {
  sample: Sample | undefined;
  selected: boolean;
  progress: () => number;
  onSelect: () => void;
  onDrag: () => void;
}

// In a narrow window the name needs the space more.
const TAG = "shrink-0 text-sm text-dim max-[900px]:hidden";
const TYPE_NAMES = { one_shot: "One-shot", loop: "Loop", unknown: "" };

export function SampleRow({ sample, selected, progress, onSelect, onDrag }: Props) {
  if (!sample) return <div className="h-full border-b border-line" />;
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
      className={`flex h-full items-center gap-4 border-b border-line px-5 ${
        selected ? "bg-selected" : "hover:bg-raised"
      } ${sample.is_missing ? "opacity-50" : ""}`}
    >
      <span className="min-w-0 flex-1 truncate" title={sample.filepath}>
        {sample.filename}
      </span>
      <span
        className={`w-32 truncate lg:w-40 ${TAG}`}
        style={{ color: kindColor(sample.category) }}
      >
        {describeCategory(sample)}
      </span>
      <span className={`hidden w-16 lg:block ${TAG}`}>{TYPE_NAMES[sample.sample_type]}</span>
      <span className={`w-18 text-right tabular-nums ${TAG}`}>
        {sample.bpm !== null && `${String(Math.round(sample.bpm * 10) / 10)} BPM`}
      </span>
      <span className={`w-14 ${TAG}`}>{sample.key && shortKey(sample.key)}</span>
      <div className="relative h-8 w-28 shrink-0 lg:w-50">
        {sample.is_missing ? (
          <span className="text-xs">File missing</span>
        ) : (
          <Waveform sampleId={sample.id} color={kindColor(sample.category)} />
        )}
        {selected && !sample.is_missing && <Playhead progress={progress} />}
      </div>
      <span className="w-14 shrink-0 text-right text-sm text-dim tabular-nums">
        {formatDuration(sample.duration_ms)}
      </span>
    </div>
  );
}

function describeCategory({ category, sub_category }: Sample): string {
  return [category, sub_category].filter(Boolean).join(" · ");
}

function shortKey(key: string): string {
  return key.replace("minor", "min").replace("major", "maj");
}

function formatDuration(milliseconds: number): string {
  if (milliseconds < 60_000) return `${(milliseconds / 1000).toFixed(2)} s`;
  const seconds = Math.round(milliseconds / 1000);
  return `${String(Math.floor(seconds / 60))}:${String(seconds % 60).padStart(2, "0")}`;
}
