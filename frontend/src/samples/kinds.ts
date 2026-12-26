import type { FilterCounts, Sample } from "../api/client";
import { t } from "../language";

export interface Kind {
  name: string;
  color: string;
  /** Bar heights of the small soundwave, in percent. */
  shape: number[];
  /** Names from backend/app/analysis/taxonomy.py. */
  categories: string[];
  /** The kind's smaller groups: sub-categories, or whole categories if it combines several. */
  parts: string[];
}

export interface PickedKind {
  kind: Kind;
  part: string | null;
}

const INSTRUMENTS = ["Keys", "Guitar", "Strings", "Brass/Wind"];

export const KINDS: Kind[] = [
  {
    name: "Drums",
    color: "oklch(0.76 0.13 42)",
    shape: [79, 34, 42, 27, 95, 30, 48, 29, 87, 28, 56, 25, 96, 28, 51, 28],
    categories: ["Drums"],
    parts: ["Kick", "Snare", "Clap", "Hi-Hat", "Cymbal", "Tom", "Percussion", "Full Loop"],
  },
  {
    name: "Bass",
    color: "oklch(0.73 0.13 255)",
    shape: [4, 74, 52, 49, 52, 41, 33, 29, 26, 21, 21, 14, 16, 11, 10, 9],
    categories: ["Bass"],
    parts: ["808/Sub", "Synth Bass", "Bass Guitar"],
  },
  {
    name: "Synth",
    color: "oklch(0.82 0.13 92)",
    shape: [28, 44, 37, 41, 55, 61, 65, 64, 58, 54, 71, 54, 61, 41, 41, 36],
    categories: ["Synth"],
    parts: ["Lead", "Pad", "Pluck", "Stab/Chord"],
  },
  {
    name: "Instruments",
    color: "oklch(0.78 0.13 150)",
    shape: [71, 59, 28, 21, 86, 52, 32, 23, 78, 48, 37, 19, 87, 48, 34, 22],
    categories: INSTRUMENTS,
    parts: INSTRUMENTS,
  },
  {
    name: "Vocals",
    color: "oklch(0.76 0.13 355)",
    shape: [4, 34, 48, 63, 61, 16, 30, 70, 86, 64, 32, 12, 51, 49, 35, 4],
    categories: ["Vocals"],
    parts: ["Phrase", "Chop", "Spoken"],
  },
  {
    name: "FX",
    color: "oklch(0.79 0.13 200)",
    shape: [4, 5, 5, 6, 10, 12, 15, 20, 25, 28, 39, 36, 56, 54, 66, 72],
    categories: ["FX"],
    parts: ["Riser", "Impact", "Sweep", "Texture", "Foley"],
  },
];

const NOT_TAGGED = "#b4a9c6";

/** The sounds without a kind. Not in KINDS, because a sound cannot be given this kind. */
export const UNTAGGED: Kind = {
  name: "Not tagged",
  color: NOT_TAGGED,
  shape: Array<number>(16).fill(12),
  categories: [],
  parts: [],
};

/** Why a sound has no kind. */
export function untaggedLabel({ analysis_status }: Sample): string {
  return {
    pending: t("Waiting"),
    analyzed: t("Unsure"),
    failed: t("Unreadable"),
  }[analysis_status];
}

/** The most exact name for what a sound is, in the user's language. */
export function kindName({ sub_category, category }: Sample): string | null {
  const name = sub_category ?? category;
  return name && t(name);
}

/** Each main category has its own color everywhere in the app. */
export function kindColor(category: string | null): string {
  const kind = KINDS.find(({ categories }) => category !== null && categories.includes(category));
  return kind?.color ?? NOT_TAGGED;
}

/** The API's filters for the sounds of this kind. */
export function kindFilters({ kind, part }: PickedKind): string[][] {
  if (kind === UNTAGGED) return [["untagged", "true"]];
  if (part !== null && kind.categories.includes(part)) return [["category", part]];
  const filters = kind.categories.map((category) => ["category", category]);
  if (part !== null) filters.push(["sub_category", part]);
  return filters;
}

export function countKind(counts: FilterCounts, { kind, part }: PickedKind): number {
  if (kind === UNTAGGED) return counts.untagged;
  const categories = counts.category.filter(({ value }) => kind.categories.includes(value));
  const options = [...categories, ...categories.flatMap((item) => item.sub_categories)];
  return options
    .filter(({ value }) => (part === null ? kind.categories.includes(value) : value === part))
    .reduce((total, { count }) => total + count, 0);
}
