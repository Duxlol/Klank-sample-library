import { useEffect, useState } from "react";
import { type Credit, fetchCredits, type Sample } from "../api/client";
import { describeMatch, type Match } from "../project/match";
import { ClickableWaveform } from "./ClickableWaveform";
import { DragButton } from "./DragButton";
import { kindColor } from "./kinds";
import { PlayButton } from "./PlayButton";
import { formatDuration } from "./timeScale";
import type { Player } from "./usePlayer";

interface Props {
  sample: Sample;
  projectBpm: number | null;
  player: Player;
  /** What changes when the loop is dragged. Null drags the original. */
  match: Match | null;
  onDrag: (original: boolean) => void;
  onFindSimilar: () => void;
  onEdit: () => void;
  onCollect: () => void;
  /** The user says that the unsure kind is right. */
  onConfirmKind: () => void;
}

const ACTION = "h-8 rounded-lg bg-raised px-3 whitespace-nowrap text-ink hover:bg-selected";
const TYPE_NAMES = { one_shot: "One-shot · ", loop: "Loop · ", unknown: "" };

const UNTAGGED_REASONS = {
  pending: "This sound is still waiting to be tagged.",
  analyzed: "The tagger was not sure what this is. Edit tags to say it yourself.",
  failed: "The tagger could not read this sound.",
};

/** The selected sound, at the bottom of the window. */
export function PlayerBar({
  sample,
  projectBpm,
  player,
  match,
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
      <PlayButton sample={sample} player={player} className="size-14" />
      <div className="min-w-0 flex-2 text-sm text-soft">
        <h2 className="truncate text-xl font-bold text-ink" title={sample.filepath}>
          {sample.filename}
        </h2>
        <p className="truncate">
          {TYPE_NAMES[sample.sample_type]}
          {formatDuration(sample.duration_ms)} · {previewSpeed(sample, match, projectBpm)}
          <span>{license}</span>
        </p>
        {sample.category === null && <p>{UNTAGGED_REASONS[sample.analysis_status]}</p>}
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
        <ClickableWaveform
          sampleId={sample.id}
          color={color}
          progress={player.progress}
          onPlayFrom={(position) => {
            player.play(sample, position);
          }}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <DragButton
          onDrag={() => {
            onDrag(false);
          }}
          className="h-14 flex-col rounded-xl px-5 font-bold text-window"
          color={color}
        >
          Drag into your project
          {match && (
            <span className="text-xs font-semibold">at {describeMatch(match, projectBpm)}</span>
          )}
        </DragButton>
        {/* In a narrower window it would cover the buttons for editing. */}
        {match && (
          <DragButton
            title="Your own file, without any change"
            onDrag={() => {
              onDrag(true);
            }}
            className="h-7 rounded-lg bg-raised text-sm hover:bg-selected max-[840px]:hidden"
          >
            Original
          </DragButton>
        )}
      </div>
    </footer>
  );
}

function previewSpeed(
  { sample_type, bpm }: Sample,
  match: Match | null,
  projectBpm: number | null,
): string {
  if (match) return `Previewing at ${describeMatch(match, projectBpm)} · `;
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

function describe(credit: Credit): string {
  return `“${credit.title ?? "Untitled"}” by ${credit.author ?? "unknown"}, ${credit.license_id}`;
}
