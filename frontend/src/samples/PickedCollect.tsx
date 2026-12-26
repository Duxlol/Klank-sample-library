import { useState } from "react";
import { type Collection, collectSamples, createCollection, errorMessage } from "../api/client";
import { NameForm } from "../collections/NameForm";
import { t } from "../language";

interface Props {
  sampleIds: number[];
  collections: Collection[];
  /** Loads the collections again. */
  onChange: () => Promise<void>;
}

/** Puts all selected sounds into a collection. */
export function PickedCollect({ sampleIds, collections, onChange }: Props) {
  const [added, setAdded] = useState<number[]>([]);
  const [error, setError] = useState<string | null>(null);

  const add = async (id: number) => {
    await collectSamples(sampleIds, id);
    setAdded((ids) => [...ids, id]);
    await onChange();
  };

  return (
    <section
      aria-label={t("Add to collection")}
      className="absolute bottom-full left-5 z-10 mb-2 flex w-80 flex-col gap-2 rounded-xl bg-ink p-4 text-window shadow-2xl"
    >
      <h2 className="text-lg font-bold">{t("Add all to a collection")}</h2>
      <div className="flex max-h-56 flex-col overflow-y-auto">
        {collections.map(({ id, name }) => (
          <button
            key={id}
            disabled={added.includes(id)}
            onClick={() => {
              setError(null);
              add(id).catch((reason: unknown) => {
                setError(errorMessage(reason));
              });
            }}
            className="flex min-h-9 items-center gap-3 rounded-lg px-2 text-left enabled:hover:bg-window/10"
          >
            <span className="min-w-0 flex-1 truncate">{name}</span>{" "}
            {added.includes(id) && <span className="text-sm font-semibold">{t("Added")}</span>}
          </button>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      <NameForm
        label={t("New collection")}
        button={t("Create")}
        onSave={async (name) => {
          const { id } = await createCollection(name);
          await add(id);
        }}
      />
    </section>
  );
}
