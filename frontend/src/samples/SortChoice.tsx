import type { Filters, Sort } from "./filters";
import { Choice } from "./FilterSentence";
import { t } from "../language";

interface Props {
  filters: Filters;
  onChange: (changes: Partial<Filters>) => void;
}

/** The order of the list. Shuffling again gives another order. */
export function SortChoice({ filters, onChange }: Props) {
  const { sort, place } = filters;
  const shuffle = () => {
    onChange({ sort: "random", seed: Math.floor(Math.random() * 2 ** 31) });
  };
  let usual = t("best first");
  if (place.view === "recent") usual = t("last used first");
  // The files of a pack belong together.
  if (place.view === "folders" && place.path !== null) usual = t("by name");
  return (
    <>
      <Choice
        label={t("Sort")}
        value={sort}
        onPick={(picked) => {
          if (picked === "random") shuffle();
          else onChange({ sort: picked as Sort });
        }}
      >
        <option value="">{usual}</option>
        <option value="newest">{t("newest first")}</option>
        <option value="bpm">{t("by BPM")}</option>
        <option value="random">{t("shuffled")}</option>
      </Choice>
      {sort === "random" && (
        <button onClick={shuffle} className="h-8 rounded-lg bg-raised px-2.5 hover:bg-selected">
          {t("Shuffle again")}
        </button>
      )}
    </>
  );
}
