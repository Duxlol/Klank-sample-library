import { Choice, Tempo } from "../samples/FilterSentence";
import { KEYS } from "../samples/keys";
import { type Project, projectBpm } from "./useProject";
import { useTapTempo } from "./useTapTempo";
import { t } from "../language";

interface Props {
  project: Project;
  onChange: (changes: Partial<Project>) => void;
  /** Whether only the sounds that fit the project are shown. */
  fits: boolean;
  onFits: (fits: boolean) => void;
  /** Leaves out the words that do not fit in the small window. */
  small?: boolean;
}

/** The project to match: "My project is at 92 BPM in A minor". */
export function ProjectSentence({ project, onChange, fits, onFits, small = false }: Props) {
  const tap = useTapTempo((bpm) => {
    onChange({ bpm: String(bpm) });
  });
  const isEmpty = projectBpm(project) === null && !project.key;

  const button = `h-9 rounded-lg ${small ? "px-2" : "px-3"}`;

  return (
    <div
      className={`flex flex-wrap items-center gap-y-1 text-soft ${small ? "gap-x-1" : "gap-x-1.5"}`}
    >
      {!small && t("My project is at")}
      <Tempo
        label={t("Project BPM")}
        value={project.bpm}
        onType={(bpm) => {
          onChange({ bpm });
        }}
      />
      BPM
      <button
        title={t("Click along with the beat")}
        onClick={tap}
        className={`${button} bg-raised text-ink hover:bg-selected`}
      >
        {t("Tap")}
      </button>
      {!small && t("in")}
      <Choice
        label={t("Project key")}
        value={project.key}
        onPick={(key) => {
          onChange({ key });
        }}
      >
        <option value="">{t("any key")}</option>
        {KEYS.map((key) => (
          <option key={key}>{key}</option>
        ))}
      </Choice>
      <button
        aria-pressed={fits && !isEmpty}
        disabled={isEmpty}
        title={isEmpty ? t("Enter the BPM or the key of your project first") : undefined}
        onClick={() => {
          onFits(!fits);
        }}
        className={`${button} disabled:opacity-50 ${small ? "ml-auto" : "ml-2"} ${
          fits && !isEmpty ? "bg-ink font-semibold text-window" : "bg-raised text-ink"
        }`}
      >
        {t("Fits my project")}
      </button>
    </div>
  );
}
