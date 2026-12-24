import { useRef } from "react";

// A longer pause starts a new count. It is one beat at 30 BPM.
const LONGEST_BEAT_MS = 2000;
// Enough to even out uneven taps, and few enough to follow a change of tempo.
const MOST_TAPS = 9;

/** Returns a function to call on each tap. From the second tap on, it reports the BPM. */
export function useTapTempo(onTempo: (bpm: number) => void): () => void {
  const taps = useRef<number[]>([]);

  return () => {
    const now = performance.now();
    const before = taps.current;
    const goesOn = now - (before.at(-1) ?? -Infinity) <= LONGEST_BEAT_MS;
    taps.current = goesOn ? [...before, now].slice(-MOST_TAPS) : [now];
    const beats = taps.current.length - 1;
    const first = taps.current[0] ?? now;
    if (beats > 0 && now > first) onTempo(Math.round((60_000 * beats) / (now - first)));
  };
}
