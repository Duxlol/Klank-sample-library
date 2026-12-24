import { isTauri } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import { type Credit, fetchCredits, type Sample } from "../api/client";
import { kindColor } from "./kinds";
import { Playhead } from "./Playhead";
import type { Player } from "./usePlayer";
import { Waveform } from "./Waveform";

interface Props {
  sample: Sample;
  projectBpm: number | null;
  player: Player;
  onDrag: () => void;
  onFindSimilar: () => void;
  onEdit: () => void;
  onCollect: () => void;
  /** The user says that the unsure kind is right. */
  onConfirmKind: () => void;
}

const ACTION = "h-8 rounded-lg bg-raised px-3 whitespace-nowrap text-ink hover:bg-selected";
const TYPE_NAMES = { one_shot: "One-shot · ", loop: "Loop · ", unknown: "" };

/** The selected sound, at the bottom of the window. */
export function PlayerBar({
  sample,
  projectBpm,
  player,
  onDrag,
  onFindSimilar,
  onEdit,
  onCollect,
  onConfirmKind,
}: Props) {
  const license = useLicense(sample.id);
  const color = kindColor(sample.category);

  return (
    <footer
      aria-label="Selected sound"
      className="flex shrink-0 items-center gap-4 bg-bar px-5 py-3.5"
    >
      <button
        aria-label={player.playing ? "Stop" : "Play"}
        onClick={() => {
          if (player.playing) player.stop();
          else player.play(sample);
        }}
        className="grid size-14 shrink-0 place-items-center rounded-full text-window"
        style={{ backgroundColor: color }}
      >
        <svg viewBox="0 0 18 18" className="size-4.5" fill="currentColor" aria-hidden>
          <path d={player.playing ? "M4 3h3.6v12H4zM10.4 3H14v12h-3.6z" : "M5 2.5v13l11-6.5z"} />
        </svg>
      </button>
      <div className="min-w-0 flex-2 text-sm text-soft">
        <h2 className="truncate text-xl font-bold text-ink" title={sample.filepath}>
          {sample.filename}
        </h2>
        <p className="truncate">
          {TYPE_NAMES[sample.sample_type]}
          {formatDuration(sample.duration_ms)} · {previewSpeed(sample, projectBpm)}
          <span>{license}</span>
        </p>
        {sample.category_unsure && (
          <p>
            Not sure this is {sample.sub_category ?? sample.category}.{" "}
            <button onClick={onConfirmKind} className="underline">
              Yes, it is
            </button>
          </p>
        )}
        <div className="mt-1.5 flex gap-1.5">
          <button onClick={onFindSimilar} className={ACTION}>
            Find similar
          </button>
          <button onClick={onEdit} className={ACTION}>
            Edit tags
          </button>
          <button onClick={onCollect} className={ACTION}>
            Collect
          </button>
        </div>
        {player.failed && <p className="text-red-400">This sound could not be played.</p>}
      </div>
      <div className="relative h-14 min-w-0 flex-1 max-[900px]:hidden">
        <Waveform sampleId={sample.id} color={color} />
        <Playhead progress={player.progress} />
      </div>
      {isTauri() && (
        <div
          draggable
          onDragStart={(event) => {
            event.preventDefault();
            onDrag();
          }}
          className="flex h-14 shrink-0 cursor-grab items-center rounded-xl px-5 font-bold text-window"
          style={{ backgroundColor: color }}
        >
          Drag into FL Studio
        </div>
      )}
    </footer>
  );
}

function previewSpeed({ sample_type, bpm }: Sample, projectBpm: number | null): string {
  if (sample_type !== "loop" || projectBpm === null) return "";
  return bpm
    ? `Previewing at ${String(projectBpm)} BPM · `
    : "BPM unknown, plays at its own speed · ";
}

function useLicense(sampleId: number): string {
  const [license, setLicense] = useState("");

  useEffect(() => {
    const request = new AbortController();
    fetchCredits(sampleId, request.signal)
      .then((credits) => {
        setLicense(credits.length > 0 ? credits.map(describe).join(" · ") : "License unknown");
      })
      .catch(() => {
        if (!request.signal.aborted) setLicense("The license could not be loaded");
      });
    return () => {
      request.abort();
    };
  }, [sampleId]);

  return license;
}

function formatDuration(milliseconds: number): string {
  if (milliseconds < 60_000) return `${(milliseconds / 1000).toFixed(2)} s`;
  const seconds = Math.round(milliseconds / 1000);
  return `${String(Math.floor(seconds / 60))}:${String(seconds % 60).padStart(2, "0")}`;
}

function describe(credit: Credit): string {
  return `“${credit.title ?? "Untitled"}” by ${credit.author ?? "unknown"}, ${credit.license_id}`;
}
