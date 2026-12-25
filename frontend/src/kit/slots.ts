import type { KitPiece, Sample } from "../api/client";

export type Slot = KitPiece["slot"];

/** A piece whose place is not empty. */
export interface FilledPiece {
  slot: Slot;
  sample: Sample;
}

export function filled(pieces: KitPiece[]): FilledPiece[] {
  return pieces.flatMap(({ slot, sample }) => (sample ? [{ slot, sample }] : []));
}
