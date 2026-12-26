import { chooseLanguage, type Language, LANGUAGES, t, useLanguage } from "../language";
import { Setting } from "./Setting";

export function LanguageSetting() {
  const language = useLanguage();
  return (
    // The English word helps whoever ended up in a language they cannot read.
    <Setting title={t("Language")} detail={language === "en" ? null : "Language"}>
      <select
        aria-label={t("Language")}
        value={language}
        onChange={(event) => {
          chooseLanguage(event.target.value as Language);
        }}
        className="h-9 rounded-lg bg-raised px-3 hover:bg-selected"
      >
        {Object.entries(LANGUAGES).map(([code, name]) => (
          <option key={code} value={code}>
            {name}
          </option>
        ))}
      </select>
    </Setting>
  );
}
