import type { Import } from "../api/client";
import { formatNumber, t } from "../language";

/** The folder being read now, above the sounds found so far. */
export function ImportProgress({ item }: { item: Import }) {
  const { folder, files_done, files_total } = item;
  return (
    <section aria-label={t("Adding a folder")} className="px-5 pt-3 text-sm text-soft">
      <p className="truncate text-base font-semibold text-ink">
        {t("Adding {folder}", { folder })}
      </p>
      <p>
        {t(
          "You can already use what is here. If you close the app, it carries on from the same place.",
        )}
      </p>
      <div className="mt-1.5 flex items-center gap-3">
        <span className="whitespace-nowrap tabular-nums">
          {files_total === null
            ? t("Looking for sounds…")
            : t("Files checked: {done} of {total}", {
                done: formatNumber(files_done),
                total: formatNumber(files_total),
              })}
        </span>
        <progress
          aria-label={t("Files checked")}
          // Without a value, the bar moves to show that the work goes on.
          value={files_total === null ? undefined : files_done}
          max={files_total ?? undefined}
          className="h-1.5 flex-1"
        />
      </div>
    </section>
  );
}
