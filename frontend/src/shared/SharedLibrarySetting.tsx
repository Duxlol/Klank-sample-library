import type { SharedLibraryStatus } from "../api/client";
import { BUTTON, Setting, Switch } from "../settings/Setting";
import { SharedMakers } from "./SharedMakers";
import { describeProgress, type SharedLibrary } from "./useSharedLibrary";
import { formatNumber, t } from "../language";

export function SharedLibrarySetting({ status, problem, turn }: SharedLibrary) {
  if (!status) return null;
  const { state } = status;
  return (
    <Setting
      title={t("Use Klank’s free library")}
      detail={
        <>
          {describe(status)} {state === "on" && <SharedMakers />}
        </>
      }
    >
      {state === "failed" ? (
        <button className={BUTTON} onClick={() => void turn(true)}>
          {t("Try again")}
        </button>
      ) : (
        <Switch
          label={t("Use Klank’s free library")}
          on={state !== "off" && state !== "removing"}
          onChange={(on) => void turn(on)}
        />
      )}
      {problem && (
        <p role="alert" className="text-sm text-red-400">
          {problem}
        </p>
      )}
    </Setting>
  );
}

function describe(status: SharedLibraryStatus): string {
  if (status.state === "on") {
    return t(
      "{count} sounds. They stay online until you drag one into your project. Then its file is saved in Music, in the folder Klank.",
      { count: formatNumber(status.sounds) },
    );
  }
  return (
    describeProgress(status) ??
    t("Tagged sounds that are free to use in your music. They stay online until you use them.")
  );
}
