const SHORTEST_SECONDS = 0.2;
const LONGEST_SECONDS = 30;

/**
 * How far along the shared time scale this length reaches, from 0 to 1. Each doubling takes the same
 * space, so that a hit and a long loop both fit.
 */
export function timePosition(milliseconds: number): number {
  const seconds = milliseconds / 1000;
  const position =
    Math.log(seconds / SHORTEST_SECONDS) / Math.log(LONGEST_SECONDS / SHORTEST_SECONDS);
  // Very short sounds still need room for a waveform.
  return Math.min(1, Math.max(0.04, position));
}

export function percent(position: number): string {
  return `${(position * 100).toFixed(1)}%`;
}

export function formatDuration(milliseconds: number): string {
  if (milliseconds < 60_000) return `${(milliseconds / 1000).toFixed(2)} s`;
  const seconds = Math.round(milliseconds / 1000);
  return `${String(Math.floor(seconds / 60))}:${String(seconds % 60).padStart(2, "0")}`;
}
