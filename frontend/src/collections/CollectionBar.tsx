import { isTauri } from "@tauri-apps/api/core";
import { useState } from "react";
import {
  type Collection,
  createCollection,
  deleteCollection,
  errorMessage,
  type KitPiece,
  renameCollection,
} from "../api/client";
import { Glide } from "../Glide";
import { OpenKit } from "../kit/OpenKit";
import { FlStudioFolder } from "./FlStudioFolder";
import { NameForm } from "./NameForm";
import { SaveCredits } from "./SaveCredits";
import { formatNumber, t } from "../language";

interface Props {
  collections: Collection[];
  picked: Collection | undefined;
  onPick: (id: number | null) => void;
  /** Loads the collections again. */
  onChange: () => Promise<void>;
  /** Changes when a sound may have another kind. */
  version: string;
  onOpenKit: (kit: KitPiece[]) => void;
}

const BUTTON = "h-9 rounded-lg px-3 whitespace-nowrap";

/** Picks, makes, renames and deletes collections, and takes their sounds or credits elsewhere. */
export function CollectionBar({
  collections,
  picked,
  onPick,
  onChange,
  version,
  onOpenKit,
}: Props) {
  const [asking, setAsking] = useState<"create" | "rename" | "delete" | "copy" | "credits" | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  const ask = (question: typeof asking) => {
    setError(null);
    setAsking(asking === question ? null : question);
  };

  const remove = async ({ id }: Collection) => {
    try {
      await deleteCollection(id);
      setAsking(null);
      onPick(collections.find((other) => other.id !== id)?.id ?? null);
      await onChange();
    } catch (reason) {
      setError(errorMessage(reason));
    }
  };

  return (
    <section aria-label={t("Your collections")} className="flex flex-col gap-3">
      <div className="flex max-h-29 flex-wrap gap-1.5 overflow-y-auto">
        {collections.map(({ id, name, count }) => (
          <button
            key={id}
            aria-pressed={id === picked?.id}
            onClick={() => {
              setAsking(null);
              onPick(id);
            }}
            className={`${BUTTON} max-w-60 truncate font-semibold ${
              id === picked?.id ? "bg-ink text-window" : "bg-raised hover:bg-selected"
            }`}
          >
            {name} <span className="font-normal">{formatNumber(count)}</span>
          </button>
        ))}
        <button
          aria-expanded={asking === "create"}
          onClick={() => {
            ask("create");
          }}
          className={`${BUTTON} border border-dashed border-[#a195b5] ${
            asking === "create" ? "bg-selected" : "hover:bg-raised"
          }`}
        >
          {t("+ New collection")}
        </button>
      </div>
      <Glide as="fold" gap={3}>
        {asking === "create" && (
          <div className="max-w-120 rounded-xl bg-bar p-3">
            <NameForm
              focused
              label={t("Name of the new collection")}
              button={t("Create")}
              onSave={async (name) => {
                const { id } = await createCollection(name);
                await onChange();
                setAsking(null);
                onPick(id);
              }}
              onCancel={() => {
                setAsking(null);
              }}
            />
          </div>
        )}
      </Glide>
      {picked && (
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="mr-auto min-w-0 truncate text-2xl font-bold">{picked.name}</h2>
          <OpenKit key={picked.id} collection={picked} version={version} onOpen={onOpenKit} />
          {isTauri() && (
            <>
              <button
                aria-expanded={asking === "copy"}
                onClick={() => {
                  ask("copy");
                }}
                className={`${BUTTON} bg-raised hover:bg-selected`}
              >
                {t("Copy to a folder")}
              </button>
              <button
                aria-expanded={asking === "credits"}
                onClick={() => {
                  ask("credits");
                }}
                className={`${BUTTON} bg-raised hover:bg-selected`}
              >
                {t("Save credits")}
              </button>
            </>
          )}
          <button
            aria-expanded={asking === "rename"}
            onClick={() => {
              ask("rename");
            }}
            className={`${BUTTON} bg-raised hover:bg-selected`}
          >
            {t("Rename")}
          </button>
          <button
            aria-expanded={asking === "delete"}
            onClick={() => {
              ask("delete");
            }}
            className={`${BUTTON} bg-raised hover:bg-selected`}
          >
            {t("Delete")}
          </button>
        </div>
      )}
      <Glide as="fold" gap={3}>
        {picked && asking === "copy" && <FlStudioFolder collection={picked} />}
      </Glide>
      <Glide as="fold" gap={3}>
        {picked && asking === "credits" && <SaveCredits collection={picked} />}
      </Glide>
      <Glide as="fold" gap={3}>
        {picked && asking === "rename" && (
          <div className="max-w-120 rounded-xl bg-bar p-3">
            <NameForm
              focused
              label={t("New name")}
              name={picked.name}
              button={t("Save")}
              onSave={async (name) => {
                await renameCollection(picked.id, name);
                await onChange();
                setAsking(null);
              }}
              onCancel={() => {
                setAsking(null);
              }}
            />
          </div>
        )}
      </Glide>
      <Glide as="fold" gap={3}>
        {picked && asking === "delete" && (
          <div className="flex flex-wrap items-center gap-2">
            <p>{t("Delete “{name}”? Its sounds stay in your library.", { name: picked.name })}</p>
            <button
              onClick={() => void remove(picked)}
              className={`${BUTTON} bg-ink font-semibold text-window`}
            >
              {t("Delete the collection")}
            </button>
            <button
              onClick={() => {
                setAsking(null);
              }}
              className={`${BUTTON} bg-raised hover:bg-selected`}
            >
              {t("Keep it")}
            </button>
          </div>
        )}
      </Glide>
      {error && (
        <p role="alert" className="text-red-400">
          {error}
        </p>
      )}
    </section>
  );
}
