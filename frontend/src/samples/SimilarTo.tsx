import { shownName } from "./shownName";
import { t } from "../language";

interface Props {
  filename: string;
  onLeave: () => void;
}

/** Which sound the list is compared with, and the way back. */
export function SimilarTo({ filename, onLeave }: Props) {
  return (
    <p className="flex items-center gap-2 text-soft">
      <span className="min-w-0 truncate">
        {t("Sounds like")} <strong className="text-ink">{shownName(filename)}</strong>
      </span>
      <button
        onClick={onLeave}
        className="h-8 shrink-0 rounded-lg bg-raised px-3 text-ink hover:bg-selected"
      >
        {t("Back to the list")}
      </button>
    </p>
  );
}
