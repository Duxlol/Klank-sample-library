import { usePlayback } from "../samples/usePlayback";
import { Setting } from "./Setting";

export function PlaybackSettings() {
  const [{ volume, repeatLoops }, change] = usePlayback();
  return (
    <>
      <Setting title="Preview volume" detail="Only for listening here. Your files stay the same.">
        <input
          type="range"
          aria-label="Preview volume"
          min={0}
          max={100}
          value={volume}
          onChange={(event) => {
            change({ volume: Number(event.target.value) });
          }}
          className="w-44 accent-ink"
        />
      </Setting>
      <Setting title="Repeat loops" detail="A loop plays on until you stop it.">
        <button
          role="switch"
          aria-label="Repeat loops"
          aria-checked={repeatLoops}
          onClick={() => {
            change({ repeatLoops: !repeatLoops });
          }}
          className={`flex h-6 w-11 rounded-full p-1 ${repeatLoops ? "justify-end bg-ink" : "bg-raised"}`}
        >
          <span className={`size-4 rounded-full ${repeatLoops ? "bg-window" : "bg-dim"}`} />
        </button>
      </Setting>
    </>
  );
}
