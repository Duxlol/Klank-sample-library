import { type ReactNode, useId, useState } from "react";
import { Glide } from "../Glide";
import { t } from "../language";
import { BUTTON, SettingGroup } from "./Setting";

interface Props {
  onClose: () => void;
  /** Goes to the setting that downloads the optional AI. */
  onShowAi: () => void;
}

/** Answers to common questions. Takes the place of the settings. */
export function HowKlankWorks({ onClose, onShowAi }: Props) {
  return (
    <main className="min-w-0 flex-1 overflow-y-auto px-7 py-5.5">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">{t("How Klank works")}</h2>
        <button autoFocus onClick={onClose} className={BUTTON}>
          {t("Back to Settings")}
        </button>
      </div>
      <SettingGroup title={t("Getting started")}>
        <Question title={t("Where do the sounds come from?")}>
          {t(
            "From Klank’s free library, from your own folders, or from both. You choose them in Settings. The free sounds stay online until you drag one into your project, and then its file is saved in Music, in the folder Klank.",
          )}
        </Question>
        <Question title={t("How do I get a sound into my project?")}>
          {t(
            "Drag it from the list into your DAW, such as FL Studio. You can also select it and drag the big button at the bottom. To take several sounds, hold Ctrl or Shift while you click them.",
          )}
        </Question>
        <Question title={t("What does the optional AI add?")}>
          <p>
            {t(
              "It listens to the sounds in your own folders and finds their kind, tempo and key. “Find similar” then also works with them, and you can search with any description. Without it, Klank goes by their names and only understands common words. The free library does not need it. It is a free download of about 740 MB, only once, and it then works without the internet.",
            )}
          </p>
          <button onClick={onShowAi} className={`${BUTTON} mt-2.5 text-ink`}>
            {t("Go to this setting")}
          </button>
        </Question>
        <Question title={t("How do I use Klank on top of my DAW?")}>
          {t(
            "Press Ctrl + Shift + Space in any program to show or hide the small window. You can choose other keys in Settings. They only work while Klank is running, and it can keep running next to the clock when you close it.",
          )}
        </Question>
        <Question title={t("What does the kit maker do?")}>
          {t(
            "It picks a kick, snare, hi-hat and bass that go together. Play them as a beat, press Swap for another sound and Keep to hold on to one. Then save the kit or drag it into your project.",
          )}
        </Question>
        <Question title={t("Which keys can I use?")}>
          {t(
            "The arrow keys ↑ and ↓ play the previous or next sound, and Space plays it again. Ctrl + F goes to the search box. Esc stops the sound and goes back to the list.",
          )}
        </Question>
      </SettingGroup>
      <SettingGroup title={t("Finding sounds")}>
        <Question title={t("I can’t find a sound")}>
          {t(
            "Look at what is picked on the left and above the list, because each choice hides other sounds. “Fits my project” also hides sounds. Choose “Every kind” and “All sounds” to see everything. A new file in your folders appears after a few seconds.",
          )}
        </Question>
        <Question title={t("Can I describe a sound instead of its name?")}>
          {t(
            "Yes. Type something like “dusty vinyl snare” in the search box and press Enter. Use English words, because Klank does not know others here. The sounds that fit best come first.",
          )}
        </Question>
        <Question title={t("What do “Not tagged” and a question mark mean?")}>
          {t(
            "“Not tagged” means that Klank does not know the kind of a sound yet, or was not sure enough. A question mark means that Klank made a guess. You can correct both with “Edit tags”.",
          )}
        </Question>
        <Question title={t("How do I keep sounds for later?")}>
          {t(
            "Click the heart next to a sound to make it a favorite. To make a group of sounds, select one and press Collect. You find them again with the buttons Favorites and Collections above the sounds.",
          )}
        </Question>
        <Question title={t("What does the cloud next to a sound mean?")}>
          {t(
            "The sound is still online. You can listen to it, and Klank downloads the real file when you drag it. The first time, you may have to drag it again when the download is ready.",
          )}
        </Question>
      </SettingGroup>
      <SettingGroup title={t("Loops and tempo")}>
        <Question title={t("How do I make loops fit my project?")}>
          {t(
            "Fill in the BPM of your project above the list, or click Tap along with the beat, and pick its key. Loops then play and land that way. You drag a copy, and the Original button gives you the file without any change.",
          )}
        </Question>
        <Question title={t("Why does a loop not follow the tempo?")}>
          {t(
            "Klank probably does not know its BPM. Select the loop, press “Edit tags” and fill in the BPM. In FL Studio, the setting “Read sample tempo information” has to be on. One-shots and sounds longer than a minute are never changed.",
          )}
        </Question>
      </SettingGroup>
      <SettingGroup title={t("When something is wrong")}>
        <Question title={t("A tag is wrong")}>
          {t(
            "Select the sound and press “Edit tags”. What you fill in always wins, and Klank never changes it back.",
          )}
        </Question>
        <Question title={t("A file is missing")}>
          {t(
            "It was moved, renamed or deleted outside Klank, or its drive is not connected. Put it back, or add its new folder in Settings. Klank keeps its tags, favorites and collections.",
          )}
        </Question>
        <Question title={t("Can Klank change or delete my own files?")}>
          {t(
            "No. Klank only reads them, and never uploads them. When you remove a folder from Klank, the files stay on your disk.",
          )}
        </Question>
        <Question title={t("Do I have to name who made a sound?")}>
          {t(
            "For the free sounds, only with a CC BY license. You see the maker and the license when you select a sound. Put the sounds of a song in a collection, and “Save credits” makes the list for you.",
          )}
        </Question>
        <Question title={t("My question is not here")}>
          {t(
            "Go back to Settings and press “Send feedback”. You can ask your question there, and you don’t need an account.",
          )}
        </Question>
      </SettingGroup>
    </main>
  );
}

function Question({ title, children }: { title: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const answer = useId();
  return (
    <div className="border-b border-line">
      <button
        aria-expanded={open}
        aria-controls={answer}
        onClick={() => {
          setOpen(!open);
        }}
        className="flex w-full items-center gap-2 py-2.5 text-left hover:text-white"
      >
        <span
          aria-hidden
          className={`text-xs text-dim motion-safe:transition-transform ${open ? "rotate-90" : ""}`}
        >
          ▶
        </span>
        {title}
      </button>
      <div id={answer}>
        <Glide as="fold">
          {open && <div className="max-w-160 pb-3.5 pl-4.5 text-soft">{children}</div>}
        </Glide>
      </div>
    </div>
  );
}
