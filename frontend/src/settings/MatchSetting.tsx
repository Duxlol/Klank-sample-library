import { usePlayback } from "../samples/usePlayback";
import { Setting, Switch } from "./Setting";
import { t } from "../language";

export function MatchSetting() {
  const [{ matchLoops }, change] = usePlayback();
  return (
    <Setting
      title={t("Match loops to my project when I drag them")}
      detail={t(
        "You drag a copy in your project's BPM and key, which FL Studio can keep in time. It is saved in the folder for copied collections. Your own file stays the same.",
      )}
    >
      <Switch
        label={t("Match loops to my project when I drag them")}
        on={matchLoops}
        onChange={(on) => {
          change({ matchLoops: on });
        }}
      />
    </Setting>
  );
}
