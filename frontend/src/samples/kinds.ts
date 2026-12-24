const DRUMS = "oklch(0.76 0.13 42)";
const BASS = "oklch(0.73 0.13 255)";
const SYNTH = "oklch(0.82 0.13 92)";
const INSTRUMENTS = "oklch(0.78 0.13 150)";
const VOCALS = "oklch(0.76 0.13 355)";
const FX = "oklch(0.79 0.13 200)";
const NOT_TAGGED = "#b4a9c6";

const COLORS: Partial<Record<string, string>> = {
  Drums: DRUMS,
  Bass: BASS,
  Synth: SYNTH,
  Keys: INSTRUMENTS,
  Guitar: INSTRUMENTS,
  Strings: INSTRUMENTS,
  "Brass/Wind": INSTRUMENTS,
  Vocals: VOCALS,
  FX,
};

/** Each main category has its own color everywhere in the app. */
export function kindColor(category: string | null): string {
  return (category && COLORS[category]) || NOT_TAGGED;
}
