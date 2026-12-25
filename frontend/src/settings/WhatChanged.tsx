import { invoke } from "@tauri-apps/api/core";
import { useRef, useState } from "react";
import changelog from "../../../CHANGELOG.md?raw";
import { BUTTON } from "./Setting";

interface Offer {
  version: string;
  notes: string | null;
}

/** A button that opens the patch notes of every version, and of an update that is waiting. */
export function WhatChanged() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [offer, setOffer] = useState<Offer | null>(null);

  const open = () => {
    dialog.current?.showModal();
    invoke<Offer | null>("find_update")
      .then(setOffer)
      .catch((reason: unknown) => {
        // The notes of the installed versions are part of the app, so they need no internet.
        console.warn("Could not look for an update's notes:", reason);
      });
  };
  const close = () => dialog.current?.close();

  return (
    <>
      <button onClick={open} className={BUTTON}>
        What changed
      </button>
      <dialog
        ref={dialog}
        aria-label="What changed"
        onClick={(event) => {
          // The dialog itself is only hit beside its content, on the darkened page.
          if (event.target === event.currentTarget) close();
        }}
        onKeyDown={(event) => {
          // Esc closes only this window, not the settings behind it.
          if (event.key === "Escape") event.stopPropagation();
        }}
        className="m-auto w-120 max-w-[90vw] rounded-2xl bg-window text-ink backdrop:bg-black/60"
      >
        <div className="flex max-h-[75vh] flex-col">
          <div className="flex items-center justify-between border-b border-line px-6 py-4">
            <h2 className="text-xl font-bold">What changed</h2>
            <button onClick={close} className={BUTTON}>
              Close
            </button>
          </div>
          <div className="flex flex-col gap-6 overflow-y-auto px-6 py-5">
            {offer?.notes && (
              <Version version={offer.version} notes={offer.notes} label="Ready to install" />
            )}
            {versions(changelog).map(([version, notes]) => (
              <Version key={version} version={version} notes={notes} />
            ))}
          </div>
        </div>
      </dialog>
    </>
  );
}

function Version({ version, notes, label }: { version: string; notes: string; label?: string }) {
  return (
    <section aria-label={`Version ${version}`}>
      <h3 className="flex items-center gap-2.5 text-lg font-semibold">
        Version {version}
        {label && (
          <span className="rounded-full bg-ink px-2.5 py-0.5 text-sm text-window">{label}</span>
        )}
      </h3>
      <ul className="mt-2 flex list-disc flex-col gap-1.5 pl-5 text-soft marker:text-dim">
        {notes
          .split("\n")
          .filter((line) => line.startsWith("- "))
          .map((line) => (
            <li key={line}>{line.slice(2)}</li>
          ))}
      </ul>
    </section>
  );
}

/** Each version in CHANGELOG.md with its notes. The text before the first one is for developers. */
function versions(text: string): [version: string, notes: string][] {
  return text
    .split(/^## /m)
    .slice(1)
    .map((section) => {
      const end = section.indexOf("\n");
      return [section.slice(0, end).trim(), section.slice(end)];
    });
}
