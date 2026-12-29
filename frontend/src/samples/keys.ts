export const ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

/** Every key, as the library writes it. A sound can also have just a note from ROOTS. */
export const KEYS = ROOTS.flatMap((root) => [`${root} major`, `${root} minor`]);
