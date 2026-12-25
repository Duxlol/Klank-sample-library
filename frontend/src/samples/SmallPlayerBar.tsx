import { isTauri } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { useEffect } from "react";
import type { Sample } from "../api/client";
import { ClickableWaveform } from "./ClickableWaveform";
import { kindColor } from "./kinds";
import { PlayButton } from "./PlayButton";
import type { Player } from "./usePlayer";

interface Props {
  sample: Sample;
  projectBpm: number | null;
  player: Player;
  onDrag: () => void;
}

/** The selected sound, at the bottom of the small window. */
export function SmallPlayerBar({ sample, projectBpm, player, onDrag }: Props) {
  const { stop } = player;
  useEffect(() => {
    // A hidden window would go on playing, out of reach of the keyboard.
    const listening = getCurrentWindow().listen("hidden", stop);
    return () => {
      void listening.then((stopListening) => {
        stopListening();
      });
    };
  }, [stop]);

  const matches = sample.sample_type === "loop" && sample.bpm && projectBpm !== null;
  let state = matches ? `Previewing at ${String(projectBpm)} BPM` : "Plays at its own speed";
  if (player.failed) state = "This sound could not be played.";
  if (sample.is_missing) state = "The file is missing. The full window can look for it.";

  return (
    <footer
      aria-label="Selected sound"
      className="flex shrink-0 flex-col gap-2.5 bg-bar px-3.5 py-3"
    >
      {!sample.is_missing && (
        <div className="relative h-9">
          <ClickableWaveform
            key={sample.id}
            sampleId={sample.id}
            color={kindColor(sample.category)}
            progress={player.progress}
            onPlayFrom={(position) => {
              player.play(sample, position);
            }}
          />
        </div>
      )}
      <div className="flex items-center gap-3">
        {!sample.is_missing && <PlayButton sample={sample} player={player} className="size-11" />}
        <div className="min-w-0 flex-1">
          <h2 className="truncate font-semibold">{sample.filename}</h2>
          <p className={`text-xs ${player.failed ? "text-red-400" : "text-soft"}`}>{state}</p>
        </div>
        {isTauri() && !sample.is_missing && (
          <div
            draggable
            onDragStart={(event) => {
              event.preventDefault();
              onDrag();
            }}
            className="flex h-11 shrink-0 cursor-grab items-center rounded-lg px-3.5 font-bold text-window"
            style={{ backgroundColor: kindColor(sample.category) }}
          >
            Drag
          </div>
        )}
      </div>
    </footer>
  );
}
