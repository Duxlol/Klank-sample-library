import { useState } from "react";
import { type AnalysisStatus, pauseAnalysis, resumeAnalysis } from "../api/client";
import { formatNumber, t, translateMessage } from "../language";

interface Props {
  analysis: AnalysisStatus | null;
  error: string | null;
  onChange: (request: Promise<AnalysisStatus>) => Promise<void>;
}

const DECLINED = "tagger declined";

/** Says how far the tagging is. Takes no space when there is nothing to say. */
export function AnalysisBar({ analysis, error, onChange }: Props) {
  const [declined, setDeclined] = useState(localStorage.getItem(DECLINED) !== null);
  if (!analysis) return null;
  if (analysis.state === "needs_download" && !error) {
    if (declined) return null;
    return (
      <section aria-label={t("Tagging")} className="flex items-center gap-3 px-5 pt-3 text-sm">
        <p className="min-w-0 flex-1 text-soft">
          {t(
            "{count} sounds are only sorted by their names. Klank can listen to them too, and find the kind, tempo and key itself. This downloads {size} MB, only once.",
            { count: formatNumber(analysis.waiting), size: megabytes(analysis.tagger_size) },
          )}
        </p>
        <button className={BUTTON} onClick={() => void onChange(resumeAnalysis())}>
          {t("Download")}
        </button>
        <button
          className={BUTTON}
          onClick={() => {
            // The settings still have it.
            localStorage.setItem(DECLINED, "yes");
            setDeclined(true);
          }}
        >
          {t("Not now")}
        </button>
      </section>
    );
  }
  const { state, waiting, failed } = analysis;
  const isActive = state === "running" || state === "failed";
  if (!isActive && waiting === 0 && failed === 0 && !error) return null;
  return (
    <section aria-label={t("Tagging")} className="flex items-center gap-3 px-5 pt-3 text-sm">
      <span
        className={`min-w-0 flex-1 truncate ${
          error || state === "failed" ? "text-red-400" : "text-soft"
        }`}
      >
        {error ?? describe(analysis)}
      </span>
      {state === "running" && analysis.downloaded_bytes === null && waiting > 0 && (
        <progress
          aria-label={t("Sounds tagged")}
          value={analysis.analyzed + failed}
          max={analysis.analyzed + failed + waiting}
          className="h-1.5 w-40"
        />
      )}
      {state === "running" && (
        <button className={BUTTON} onClick={() => void onChange(pauseAnalysis())}>
          {t("Pause")}
        </button>
      )}
      {(state === "paused" || state === "failed") && (
        <button className={BUTTON} onClick={() => void onChange(resumeAnalysis())}>
          {state === "paused" ? t("Resume") : t("Try again")}
        </button>
      )}
    </section>
  );
}

const BUTTON = "rounded-lg bg-raised px-3 py-1 hover:bg-selected";

function describe(analysis: AnalysisStatus): string {
  const { state, waiting, analyzed, failed, downloaded_bytes, download_size } = analysis;
  if (state === "failed") {
    const reason = analysis.error ? translateMessage(analysis.error) : t("unknown reason");
    return t("Tagging stopped: {reason}", { reason });
  }
  if (downloaded_bytes !== null && download_size !== null) {
    return t("Downloading the tagger, only this once: {done} of {total} MB", {
      done: megabytes(downloaded_bytes),
      total: megabytes(download_size),
    });
  }
  const done = analyzed + failed;
  const unreadable =
    failed > 0 ? t(", {count} could not be read", { count: formatNumber(failed) }) : "";
  const numbers = { done: formatNumber(done), total: formatNumber(done + waiting) };
  if (state === "paused") {
    return t("Tagging paused at {done} of {total} sounds", numbers) + unreadable;
  }
  return waiting > 0
    ? t("Tagging sounds: {done} of {total} sounds", numbers) + unreadable
    : t("Tagged {done} of {total} sounds", numbers) + unreadable;
}

export function megabytes(bytes: number): string {
  return formatNumber(Math.round(bytes / 1_000_000));
}
