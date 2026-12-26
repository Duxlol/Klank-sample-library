import { isTauri } from "@tauri-apps/api/core";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { TaggerSetting } from "../analysis/TaggerSetting";
import type { useAnalysis } from "../analysis/useAnalysis";
import type { Import } from "../api/client";
import { ImportPanel } from "../imports/ImportPanel";
import { SharedLibrarySetting } from "../shared/SharedLibrarySetting";
import type { SharedLibrary } from "../shared/useSharedLibrary";
import { BackgroundSettings } from "./BackgroundSettings";
import { FeedbackSetting } from "./FeedbackSetting";
import { FlStudioFolderSetting } from "./FlStudioFolderSetting";
import { HotkeySetting } from "./HotkeySetting";
import { HowKlankWorks } from "./HowKlankWorks";
import { LanguageSetting } from "./LanguageSetting";
import { MatchSetting } from "./MatchSetting";
import { PlaybackSettings } from "./PlaybackSettings";
import { BUTTON, Setting, SettingGroup } from "./Setting";
import { VersionSetting } from "./VersionSetting";
import { smoothly } from "../smoothly";
import { t } from "../language";

interface Props {
  imports: Import[];
  shared: SharedLibrary;
  tagging: ReturnType<typeof useAnalysis>;
  running: boolean;
  problem: string | null;
  onRun: (action: () => Promise<Import | null>) => Promise<void>;
  onUpdateFound: () => void;
  onClose: () => void;
}

/** Takes the place of the list of sounds in the full window. */
export function Settings({
  imports,
  shared,
  tagging,
  running,
  problem,
  onRun,
  onUpdateFound,
  onClose,
}: Props) {
  const [explaining, setExplaining] = useState(false);
  const explain = (next: boolean) => {
    smoothly("page", () => {
      setExplaining(next);
    });
  };
  const aiSetting = useRef<HTMLDivElement>(null);
  const showAiSetting = () => {
    smoothly("page", () => {
      flushSync(() => {
        setExplaining(false);
      });
      aiSetting.current?.scrollIntoView({ block: "center" });
      aiSetting.current?.querySelector("button")?.focus();
    });
  };
  const closeWithEsc = useEffectEvent((event: KeyboardEvent) => {
    if (event.key !== "Escape") return;
    if (explaining) explain(false);
    else onClose();
  });
  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      closeWithEsc(event);
    };
    window.addEventListener("keydown", listener);
    return () => {
      window.removeEventListener("keydown", listener);
    };
  }, []);

  if (explaining) {
    return (
      <HowKlankWorks
        onClose={() => {
          explain(false);
        }}
        onShowAi={showAiSetting}
      />
    );
  }
  return (
    <main className="min-w-0 flex-1 overflow-y-auto px-7 py-5.5">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">{t("Settings")}</h2>
        <button onClick={onClose} className={BUTTON}>
          {t("Close")}
        </button>
      </div>
      <div className="mt-3">
        <Setting
          title={t("How Klank works")}
          detail={t("Can’t find something, or is something unclear? Look here.")}
        >
          <button
            onClick={() => {
              explain(true);
            }}
            className="h-9 rounded-lg bg-ink px-4 font-bold whitespace-nowrap text-window"
          >
            {t("Show me")}
          </button>
        </Setting>
        <LanguageSetting />
      </div>
      <SettingGroup title={t("Klank’s library")}>
        <SharedLibrarySetting {...shared} />
      </SettingGroup>
      <SettingGroup title={t("Sound folders")}>
        <ImportPanel imports={imports} running={running} problem={problem} onRun={onRun} />
        <div ref={aiSetting}>
          <TaggerSetting
            analysis={tagging.analysis}
            error={tagging.error}
            onChange={tagging.update}
          />
        </div>
      </SettingGroup>
      <SettingGroup title={t("Playing sounds")}>
        <PlaybackSettings />
      </SettingGroup>
      {isTauri() && (
        <>
          <SettingGroup title="DAW">
            <HotkeySetting />
            <FlStudioFolderSetting />
            <MatchSetting />
          </SettingGroup>
          <SettingGroup title="App">
            <BackgroundSettings />
            <FeedbackSetting />
            <VersionSetting onUpdateFound={onUpdateFound} />
          </SettingGroup>
        </>
      )}
    </main>
  );
}
