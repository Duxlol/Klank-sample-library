import type { Sample } from "../api/client";
import { describeMatch, isLoop, type Match } from "../project/match";
import { ClickableWaveform } from "./ClickableWaveform";
import { DragButton } from "./DragButton";
import { kindColor, kindName } from "./kinds";
import { PlayButton } from "./PlayButton";
import { shownName } from "./shownName";
import type { Player } from "./usePlayer";
import { t } from "../language";

interface Props {
  sample: Sample;
  projectBpm: number | null;
  player: Player;
  /** What changes when the loop is dragged. Null drags the original. */
  match: Match | null;
  onSetBpm: () => void;
  onDrag: (original: boolean) => void;
  onFindSimilar: () => void;
  pickingKind: boolean;
  /** Opens or closes the menu of kinds. */
  onPickKind: () => void;
}

/** The selected sound, at the bottom of the small window. */
export function SmallPlayerBar({
  sample,
  projectBpm,
  player,
  match,
  onSetBpm,
  onDrag,
  onFindSimilar,
  pickingKind,
  onPickKind,
}: Props) {
  const color = kindColor(sample.category);
  const kind = kindName(sample);
  let state: string | null = null;
  if (sample.bpm && projectBpm !== null && isLoop(sample))
    state = t("At {change}", { change: `${String(projectBpm)} BPM` });
  if (sample.sample_type === "loop" && sample.bpm === null) state = t("BPM unknown");
  const change = match && describeMatch(match);
  if (change) state = t("At {change}", { change });
  if (player.failed)
    state = sample.is_online ? t("Could not be downloaded.") : t("Could not be played.");
  if (sample.is_missing) state = t("The file is missing. The full window can look for it.");

  return (
    <footer
      aria-label={t("Selected sound")}
      className="flex shrink-0 flex-col gap-2.5 bg-bar px-3.5 py-3"
    >
      {!sample.is_missing && (
        <div className="relative h-9">
          <ClickableWaveform
            key={sample.id}
            sampleId={sample.id}
            color={color}
            progress={player.playing ? player.progress : undefined}
            onPlayFrom={(position) => {
              player.play(sample, position);
            }}
          />
        </div>
      )}
      <div className="flex items-center gap-3">
        {!sample.is_missing && <PlayButton sample={sample} player={player} className="size-11" />}
        <div className="min-w-0 flex-1">
          <h2 className="truncate font-semibold">{shownName(sample.filename)}</h2>
          <div className="mt-0.5 flex items-center gap-2 text-xs">
            {!sample.is_missing && (
              <>
                <button
                  aria-label={t("Kind: {kind}. Change it", { kind: kind ?? t("unknown") })}
                  aria-expanded={pickingKind}
                  onClick={onPickKind}
                  className="flex h-6 shrink-0 items-center gap-1 rounded-md px-2 font-semibold text-window hover:brightness-110"
                  style={{ backgroundColor: color }}
                >
                  {kind ? `${kind}${sample.category_unsure ? "?" : ""}` : t("Set kind")}
                  <span aria-hidden>{pickingKind ? "▾" : "▴"}</span>
                </button>
                <button
                  onClick={onFindSimilar}
                  className="h-6 shrink-0 rounded-md bg-raised px-2 hover:bg-selected"
                >
                  {t("Find similar")}
                </button>
              </>
            )}
            {!match && state && <State text={state} failed={player.failed} />}
          </div>
          {/* The two buttons beside it leave room for a line of its own, where it fits. */}
          {match && state && <State text={state} failed={player.failed} />}
          {match && !state && (
            <button onClick={onSetBpm} className="mt-0.5 block text-xs text-soft underline">
              {t("Set your project's BPM")}
            </button>
          )}
        </div>
        {!sample.is_missing && (
          <div className="flex shrink-0 flex-col gap-1">
            <DragButton
              title={change ? t("At {change}", { change }) : undefined}
              onDrag={() => {
                onDrag(false);
              }}
              className={`rounded-lg px-3.5 font-bold text-window ${match ? "h-8" : "h-11"}`}
              color={color}
            >
              {t("Drag")}
            </DragButton>
            {match && (
              <DragButton
                title={t("Your own file, without any change")}
                onDrag={() => {
                  onDrag(true);
                }}
                className="h-6 rounded-md bg-raised px-2 text-xs hover:bg-selected"
              >
                {t("Original")}
              </DragButton>
            )}
          </div>
        )}
      </div>
    </footer>
  );
}

function State({ text, failed }: { text: string; failed: boolean }) {
  return (
    <p className={`mt-0.5 truncate text-xs ${failed ? "text-red-400" : "text-soft"}`}>{text}</p>
  );
}
