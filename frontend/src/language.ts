import { useSyncExternalStore } from "react";
import * as portuguese from "./portuguese";
import * as german from "./german";
import * as french from "./french";
import * as dutch from "./dutch";
import * as spanish from "./spanish";

/** To add a language, give it a name here and a file like dutch.ts. */
export const LANGUAGES = {
  en: "English",
  nl: "Nederlands",
  es: "Español",
  pt: "Português (Brasil)",
  de: "Deutsch",
  fr: "Français",
};
export type Language = keyof typeof LANGUAGES;

export const TRANSLATIONS: Record<Language, Record<string, string>> = {
  en: {},
  nl: { ...dutch.TEXTS, ...dutch.MESSAGES },
  es: { ...spanish.TEXTS, ...spanish.MESSAGES },
  pt: { ...portuguese.TEXTS, ...portuguese.MESSAGES },
  de: { ...german.TEXTS, ...german.MESSAGES },
  fr: { ...french.TEXTS, ...french.MESSAGES },
};

const CHOSEN = "language";
const listeners = new Set<() => void>();

/** What the user chose, or else the language of Windows. */
export function language(): Language {
  const code = localStorage.getItem(CHOSEN) ?? navigator.language.slice(0, 2);
  return code in LANGUAGES ? (code as Language) : "en";
}

export function chooseLanguage(chosen: Language) {
  localStorage.setItem(CHOSEN, chosen);
  listeners.forEach((listener) => {
    listener();
  });
}

/** Draws the component again when the language changes, also in another window of the app. */
export function useLanguage(): Language {
  return useSyncExternalStore(listen, language);
}

function listen(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

type Values = Record<string, string | number>;

/**
 * The text in the user's language, or in English if it has no translation. "{name}" becomes
 * values.name. Call it while drawing, because the language can change.
 */
export function t(text: string, values: Values = {}): string {
  const translated = TRANSLATIONS[language()][text] ?? text;
  return translated.replace(/\{(\w+)\}/g, (whole, name: string) =>
    name in values ? String(values[name]) : whole,
  );
}

/** Picks the text for one or for several. "{count}" becomes the number. */
export function plural(count: number, one: string, several: string, values: Values = {}): string {
  return t(count === 1 ? one : several, { count: formatNumber(count), ...values });
}

export function formatNumber(number: number): string {
  return number.toLocaleString(language());
}

/** Takes at most four characters below a million, such as "1.9k". Never says more than there are. */
export function shortNumber(number: number): string {
  if (number < 1000) return formatNumber(number);
  const thousands = number / 1000;
  return `${formatNumber(thousands < 10 ? Math.floor(thousands * 10) / 10 : Math.floor(thousands))}k`;
}

/** Translates a message from the backend or the Windows part, which only write English. */
export function translateMessage(message: string): string {
  const translations = TRANSLATIONS[language()];
  if (message in translations) return t(message);
  for (const text of Object.keys(translations).filter((key) => key.includes("{detail}"))) {
    const [before = "", after = ""] = text.split("{detail}");
    if (message.startsWith(before) && message.endsWith(after)) {
      const detail = message.slice(before.length, message.length - after.length);
      return t(text, { detail });
    }
  }
  return message;
}
