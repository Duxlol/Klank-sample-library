import { usePlayback } from "../samples/usePlayback";
import { Setting, Switch } from "./Setting";
import { t } from "../language";

export function PlaybackSettings() {
  const [{ volume, repeatLoops }, change] = usePlayback();
  return (
    <>
      <Setting
        title={t("Preview volume")}
        detail={t("Only for listening here. Your files stay the same.")}
      >
        <input
          type="range"
          aria-label={t("Preview volume")}
          min={0}
          max={100}
          value={volume}
          onChange={(event) => {
            change({ volume: Number(event.target.value) });
          }}
          className="w-44 accent-ink"
        />
      </Setting>
      <Setting title={t("Repeat loops")} detail={t("A loop plays on until you stop it.")}>
        <Switch
          label={t("Repeat loops")}
          on={repeatLoops}
          onChange={(on) => {
            change({ repeatLoops: on });
          }}
        />
      </Setting>
    </>
  );
}
