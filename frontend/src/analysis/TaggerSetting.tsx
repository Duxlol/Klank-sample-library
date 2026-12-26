import { type AnalysisStatus, resumeAnalysis } from "../api/client";
import { BUTTON, Setting } from "../settings/Setting";
import { megabytes } from "./AnalysisBar";
import { t, translateMessage } from "../language";

interface Props {
  analysis: AnalysisStatus | null;
  error: string | null;
  onChange: (request: Promise<AnalysisStatus>) => Promise<void>;
}

/** The part that listens to sounds, which not everyone needs. */
export function TaggerSetting({ analysis, error, onChange }: Props) {
  if (!analysis) return null;
  const { has_tagger, state, downloaded_bytes, download_size, tagger_size } = analysis;
  const downloading = downloaded_bytes !== null && download_size !== null;
  let detail = t(
    "Finds the kind, tempo and key of your own sounds, and lets you search with any description. Klank’s free library does not need it.",
  );
  if (downloading) {
    detail = t("Downloading: {done} of {total} MB", {
      done: megabytes(downloaded_bytes),
      total: megabytes(download_size),
    });
  }
  const problem =
    error ?? (state === "failed" && analysis.error ? translateMessage(analysis.error) : null);
  return (
    <Setting title={t("Let Klank listen to your sounds")} detail={detail}>
      {has_tagger ? (
        <span className="text-soft">{t("Downloaded")}</span>
      ) : (
        !downloading && (
          <button className={BUTTON} onClick={() => void onChange(resumeAnalysis())}>
            {t("Download {size} MB", { size: megabytes(tagger_size) })}
          </button>
        )
      )}
      {problem && (
        <p role="alert" className="text-sm text-red-400">
          {problem}
        </p>
      )}
    </Setting>
  );
}
