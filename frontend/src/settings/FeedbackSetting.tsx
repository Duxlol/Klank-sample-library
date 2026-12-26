import { getVersion } from "@tauri-apps/api/app";
import { useRef, useState } from "react";
import {
  errorMessage,
  type FeedbackLinks,
  fetchFeedbackLinks,
  openFeedbackPage,
} from "../api/client";
import { BUTTON, Setting } from "./Setting";
import { TextDialog } from "./TextDialog";
import { t } from "../language";

type Page = "form" | "github";

/** Leads to a web form for problems and ideas, and shows what Klank fills in there. */
export function FeedbackSetting() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [links, setLinks] = useState<FeedbackLinks | null>(null);
  const [notOpened, setNotOpened] = useState<Page | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const show = async () => {
    dialog.current?.showModal();
    setProblem(null);
    setNotOpened(null);
    try {
      setLinks(await fetchFeedbackLinks(await getVersion()));
    } catch (error) {
      setProblem(errorMessage(error));
    }
  };

  const open = async (page: Page) => {
    setProblem(null);
    setNotOpened(null);
    try {
      await openFeedbackPage(page, await getVersion());
    } catch (error) {
      setProblem(errorMessage(error));
      setNotOpened(page);
    }
  };

  return (
    <Setting title={t("Feedback")} detail={t("Report a problem or share an idea.")}>
      <button onClick={() => void show()} className={BUTTON}>
        {t("Send feedback")}
      </button>
      <TextDialog title={t("Send feedback")} dialog={dialog}>
        <p className="text-soft">
          {t(
            "Something broken, or an idea? A short form opens in your browser. You don’t need an account.",
          )}
        </p>
        {links && (
          <>
            <div className="rounded-xl bg-field px-4 py-3">
              <p className="text-sm text-dim">{t("Already filled in for you")}</p>
              <p className="mt-1 font-semibold">{links.versions}</p>
              <p className="mt-2 text-sm text-dim">
                {t(
                  "Klank adds nothing else. You can change it on the page, and nothing is sent until you submit it there.",
                )}
              </p>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={() => void open("form")}
                className="h-11 rounded-xl bg-ink px-5 font-bold text-window"
              >
                {t("Open the form")}
              </button>
              <button onClick={() => void open("github")} className={BUTTON}>
                {t("Use GitHub instead")}
              </button>
            </div>
          </>
        )}
        {problem && (
          <p role="alert" className="text-red-400">
            {problem}
          </p>
        )}
        {links && notOpened && (
          <p className="text-sm text-soft">
            {t("You can copy this link into your browser:")}
            <span className="mt-1 block break-all select-all">{links[notOpened]}</span>
          </p>
        )}
        <p className="border-t border-line pt-4 text-sm text-dim">
          {t(
            "Is something wrong with one sound from Klank’s library? Select it and press Report instead.",
          )}
        </p>
      </TextDialog>
    </Setting>
  );
}
