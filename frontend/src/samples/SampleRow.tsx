import type { Sample } from "../api/client";
import { Playhead } from "./Playhead";
import { Waveform } from "./Waveform";

interface Props {
  sample: Sample | undefined;
  selected: boolean;
  progress: () => number;
  onSelect: () => void;
}

export function SampleRow({ sample, selected, progress, onSelect }: Props) {
  if (!sample) return <div className="h-full border-b border-neutral-800" />;
  return (
    <div
      role="option"
      aria-selected={selected}
      onMouseDown={onSelect}
      className={`flex h-full items-center gap-4 border-b border-neutral-800 px-4 ${
        selected ? "bg-neutral-700" : "hover:bg-neutral-800"
      } ${sample.is_missing ? "opacity-50" : ""}`}
    >
      <span className="min-w-0 flex-1 truncate" title={sample.filepath}>
        {sample.filename}
      </span>
      <div className="relative w-50 shrink-0">
        {sample.is_missing ? (
          <span className="text-xs">File missing</span>
        ) : (
          <Waveform sampleId={sample.id} />
        )}
        {selected && !sample.is_missing && <Playhead progress={progress} />}
      </div>
      <span className="w-14 shrink-0 text-right text-sm text-neutral-400 tabular-nums">
        {formatDuration(sample.duration_ms)}
      </span>
    </div>
  );
}

function formatDuration(milliseconds: number): string {
  if (milliseconds < 60_000) return `${(milliseconds / 1000).toFixed(2)} s`;
  const seconds = Math.round(milliseconds / 1000);
  return `${String(Math.floor(seconds / 60))}:${String(seconds % 60).padStart(2, "0")}`;
}
