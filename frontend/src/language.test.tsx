import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { MESSAGES } from "./dutch";
import {
  chooseLanguage,
  language,
  plural,
  shortNumber,
  t,
  TRANSLATIONS,
  translateMessage,
  useLanguage,
} from "./language";
import { LanguageSetting } from "./settings/LanguageSetting";

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("Klank follows the language of Windows until another one is chosen", () => {
  vi.stubGlobal("navigator", { language: "nl-BE" });
  expect(language()).toBe("nl");
  vi.stubGlobal("navigator", { language: "sv-SE" });
  expect(language()).toBe("en");
  chooseLanguage("nl");
  expect(language()).toBe("nl");
});

test("choosing a language changes the texts at once", () => {
  function Example() {
    useLanguage();
    return <p>{t("Every kind")}</p>;
  }
  render(
    <>
      <LanguageSetting />
      <Example />
    </>,
  );
  fireEvent.change(screen.getByRole("combobox", { name: "Language" }), { target: { value: "nl" } });
  expect(screen.getByText("Alle soorten")).toBeTruthy();
  expect(screen.getByRole("combobox", { name: "Taal" })).toBeTruthy();
});

test("a text without a translation stays in English", () => {
  chooseLanguage("nl");
  expect(t("Not in the list, {name}", { name: "Kick" })).toBe("Not in the list, Kick");
  expect(translateMessage("Something nobody knows")).toBe("Something nobody knows");
});

test("numbers and messages from the backend are translated", () => {
  chooseLanguage("nl");
  expect(plural(15533, "1 sound", "{count} sounds")).toBe("15.533 geluiden");
  expect(plural(1, "1 sound", "{count} sounds")).toBe("1 geluid");
  expect(translateMessage("There is no such sound.")).toBe("Dit geluid bestaat niet meer.");
  expect(translateMessage("The folder could not be made: Access is denied")).toBe(
    "De map kon niet worden gemaakt: Access is denied",
  );
});

const TRANSLATED = Object.entries(TRANSLATIONS).filter(([code]) => code !== "en");

describe.each(TRANSLATED)("the translation %s", (_, translation) => {
  const files = import.meta.glob<string>(["./*.tsx", "./*/*.{ts,tsx}", "!./**/*.test.*"], {
    eager: true,
    query: "?raw",
    import: "default",
  });
  const source = Object.values(files).join("\n");

  test("has every text", () => {
    const calls = source.matchAll(/(?<![\w.])(?:t|plural)\((?:[^"`)]|"(?:[^"\\]|\\.)*")*\)/g);
    const texts = [...calls]
      .flatMap(([call]) => [...call.matchAll(/"((?:[^"\\]|\\.)+)"/g)])
      .map(([, text = ""]) => text);
    expect(texts.length).toBeGreaterThan(300);
    expect(texts.filter((text) => !(text in translation))).toEqual([]);
  });

  test("has no text that the app does not use", () => {
    const isUsed = (text: string) => source.includes(`"${text}"`) || source.includes(` ${text}: `);
    expect(Object.keys(translation).filter((text) => !(text in MESSAGES) && !isUsed(text))).toEqual(
      [],
    );
  });

  test("keeps the parts that are filled in", () => {
    expect(Object.keys(MESSAGES).filter((text) => !(text in translation))).toEqual([]);
    const parts = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort();
    for (const [english, translated] of Object.entries(translation)) {
      expect(parts(translated), english).toEqual(parts(english));
    }
  });
});

test("large numbers are shortened without rounding up", () => {
  const short = [7, 999, 1000, 1999, 9999, 62_900, 123_456].map(shortNumber);
  expect(short).toEqual(["7", "999", "1k", "1.9k", "9.9k", "62k", "123k"]);
  chooseLanguage("nl");
  expect(shortNumber(1900)).toBe("1,9k");
});
