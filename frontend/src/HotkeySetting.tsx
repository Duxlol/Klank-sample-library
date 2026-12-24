import { invoke } from "@tauri-apps/api/core";
import { type KeyboardEvent, useEffect, useState } from "react";
import { errorMessage } from "./api/client";

/** Opens the small window, and shows and changes the keys that do so from FL Studio. */
export function HotkeySetting() {
  const [keys, setKeys] = useState("");
  const [works, setWorks] = useState(true);
  const [choosing, setChoosing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    invoke<[string, boolean]>("hotkey")
      .then(([keys, works]) => {
        setKeys(keys);
        setWorks(works);
      })
      .catch((reason: unknown) => {
        setError(errorMessage(reason));
      });
  }, []);

  const choose = async (chosen: string) => {
    setChoosing(false);
    setError(null);
    try {
      await invoke("set_hotkey", { keys: chosen });
      setKeys(chosen);
      setWorks(true);
    } catch (reason) {
      setError(errorMessage(reason));
    }
  };

  const listen = (event: KeyboardEvent) => {
    if (!choosing || event.key === "Tab") return;
    // The keys are not meant for the list of sounds.
    event.preventDefault();
    event.stopPropagation();
    if (event.key === "Escape") setChoosing(false);
    const pressed = combination(event);
    if (pressed) void choose(pressed);
  };

  return (
    <div className="px-3 text-sm text-dim">
      <button
        title="A small window that stays on top of FL Studio"
        onClick={() => {
          setError(null);
          invoke("show_small_window").catch((reason: unknown) => {
            setError(errorMessage(reason));
          });
        }}
        className="mb-1 block h-9 w-full rounded-lg bg-raised text-base text-ink hover:bg-selected"
      >
        Small window
      </button>
      <button
        title="Change the keys that show or hide the small window from any program"
        aria-label={choosing ? undefined : `Hotkey ${keys}, change`}
        onClick={() => {
          setChoosing(!choosing);
        }}
        onKeyDown={listen}
        onBlur={() => {
          setChoosing(false);
        }}
        className="text-left hover:text-ink"
      >
        {choosing ? "Press new keys, such as Ctrl+Alt+L" : `Hotkey: ${keys}`}
      </button>
      {!works && <p className="text-red-400">Another program uses these keys. Click to change.</p>}
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </div>
  );
}

const MODIFIERS = ["Control", "Alt", "Shift", "Meta", "AltGraph"];

/**
 * The pressed keys as Tauri writes them, such as "Ctrl+Shift+Space", or null while they are
 * not enough. One key with only Ctrl, such as Ctrl+S, would be taken away from every program.
 */
function combination(event: KeyboardEvent): string | null {
  const held = [event.ctrlKey && "Ctrl", event.altKey && "Alt", event.shiftKey && "Shift"].filter(
    (name) => name !== false,
  );
  if (held.length < 2 || MODIFIERS.includes(event.key)) return null;
  // The place of the key on the keyboard, so that Shift does not turn 1 into an exclamation mark.
  return [...held, event.code.replace(/^(Key|Digit)/, "")].join("+");
}
