import { isTauri } from "@tauri-apps/api/core";
import { useMemo, useState } from "react";
import { type Import, startImport } from "./api/client";
import { AnalysisBar } from "./analysis/AnalysisBar";
import { useAnalysis } from "./analysis/useAnalysis";
import { CollectionBar } from "./collections/CollectionBar";
import { useCollections } from "./collections/useCollections";
import { HotkeySetting } from "./HotkeySetting";
import { ImportPanel, startChosen } from "./imports/ImportPanel";
import { ImportProgress } from "./imports/ImportProgress";
import { useFolderDrop } from "./imports/useFolderDrop";
import { useImports } from "./imports/useImports";
import { MissingNotice } from "./missing/MissingNotice";
import { useMissingCount } from "./missing/useMissingCount";
import { ProjectSentence } from "./project/ProjectSentence";
import { projectBpm, useProject } from "./project/useProject";
import { type Filters, filtersInUse, NO_FILTERS, toQuery } from "./samples/filters";
import { FilterSentence } from "./samples/FilterSentence";
import { KindList } from "./samples/KindList";
import { NoMatches } from "./samples/NoMatches";
import { PlacePicker } from "./samples/PlacePicker";
import { SampleList } from "./samples/SampleList";
import { SearchBox } from "./samples/SearchBox";
import { useCounts } from "./samples/useCounts";
import { EmptyLibrary, NotOpened, Opening } from "./Screens";
import { useDebounced } from "./useDebounced";

const TYPING_PAUSE_MS = 150;

export function App() {
  const folders = useImports();
  const { imports, error, refresh, problem, run } = folders;
  const dropping = useFolderDrop((paths) => {
    void run(() => {
      const [folder, another] = paths;
      if (!folder || another) throw new Error("Drop one folder at a time.");
      return startImport(folder);
    });
  });

  let content;
  if (imports === null) {
    content = error ? <NotOpened error={error} onRetry={() => void refresh()} /> : <Opening />;
  } else if (imports.length === 0) {
    content = (
      <EmptyLibrary problem={problem} onChoose={(choice) => void run(() => startChosen(choice))} />
    );
  } else {
    content = <Library {...folders} imports={imports} />;
  }
  return (
    <>
      {content}
      {dropping && (
        <div className="fixed inset-3 z-20 grid place-items-center rounded-2xl border-2 border-dashed border-ink bg-window/90 text-2xl font-bold">
          Drop the folder to add its sounds
        </div>
      )}
    </>
  );
}

interface LibraryProps extends Omit<ReturnType<typeof useImports>, "refresh"> {
  imports: Import[];
}

function Library({ imports, running, error, problem, run, started }: LibraryProps) {
  const [project, changeProject] = useProject();
  const [picked, setFilters] = useState(NO_FILTERS);
  // Clearing the filters does not change the project.
  const filters = useMemo(() => ({ ...picked, project }), [picked, project]);
  const search = useDebounced(filters.search, TYPING_PAUSE_MS);
  const bpmMin = useDebounced(filters.bpmMin, TYPING_PAUSE_MS);
  const bpmMax = useDebounced(filters.bpmMax, TYPING_PAUSE_MS);
  const settledBpm = useDebounced(project.bpm, TYPING_PAUSE_MS);
  const settled = useMemo(
    () => ({
      ...filters,
      search,
      bpmMin,
      bpmMax,
      project: { ...filters.project, bpm: settledBpm },
    }),
    [filters, search, bpmMin, bpmMax, settledBpm],
  );
  const query = toQuery(settled);
  const change = (changes: Partial<Filters>) => {
    setFilters((current) => ({ ...current, ...changes }));
  };

  const tagging = useAnalysis(running);
  const [removed, setRemoved] = useState(0);
  const [changes, setChanges] = useState(0);
  const hasNewSounds = imports.some((item) => item.status === "running" && item.files_added > 0);
  const libraryVersion = [started, running, hasNewSounds, removed].join("/");
  const analyzed = tagging.analysis?.analyzed ?? 0;
  // The sidebar shows what every kind would give, so the picked kind is left out.
  const { counts, tags } = useCounts(
    toQuery({
      ...settled,
      kind: null,
      description: null,
      similar: null,
      search: settled.description ? "" : search,
    }),
    `${libraryVersion}/${String(analyzed)}/${String(changes)}`,
  );

  const missing = useMissingCount(libraryVersion);
  const collected = useCollections(libraryVersion);
  const { place } = filters;
  const collection =
    place.view === "collections"
      ? collected.collections?.find(({ id }) => id === place.id)
      : undefined;
  const pickCollection = (id: number | null) => {
    change({ place: { view: "collections", id } });
  };

  return (
    <div className="flex h-screen">
      <aside className="flex w-56 shrink-0 flex-col bg-sidebar px-2.5 pb-3.5">
        <h1 className="px-3 pt-5.5 pb-3.5 text-lg font-bold">Sample Library</h1>
        <KindList
          counts={counts}
          type={settled.type}
          picked={filters.kind}
          onPick={(kind) => {
            change({ kind });
          }}
        />
        <div className="mt-3 flex min-h-0 flex-col gap-2">
          {isTauri() && <HotkeySetting />}
          <ImportPanel imports={imports} running={running} problem={problem} onRun={run} />
        </div>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        <div className="flex flex-col gap-3 px-5 pt-3.5">
          <div className="flex flex-wrap gap-2">
            <SearchBox filters={filters} onChange={change} />
            <PlacePicker
              view={place.view}
              onPick={(view) => {
                if (view === "collections") pickCollection(collected.collections?.[0]?.id ?? null);
                else change({ place: { view } });
              }}
            />
          </div>
          {place.view === "collections" && collected.collections && (
            <CollectionBar
              collections={collected.collections}
              picked={collection}
              onPick={pickCollection}
              onChange={collected.refresh}
            />
          )}
          <div className="flex items-center gap-3">
            <FilterSentence filters={filters} counts={counts} tags={tags} onChange={change} />
            {filtersInUse(filters).length > 0 && (
              <button
                onClick={() => {
                  setFilters({ ...NO_FILTERS, place });
                }}
                className="shrink-0 underline"
              >
                Clear all
              </button>
            )}
          </div>
          <ProjectSentence
            project={project}
            onChange={changeProject}
            fits={filters.fitsProject}
            onFits={(fitsProject) => {
              change({ fitsProject });
            }}
          />
          {filters.similar && (
            <p className="flex items-center gap-2 text-soft">
              <span className="min-w-0 truncate">
                Sounds like <strong className="text-ink">{filters.similar.filename}</strong>
              </span>
              <button
                onClick={() => {
                  change({ similar: null });
                }}
                className="h-8 shrink-0 rounded-lg bg-raised px-3 text-ink hover:bg-selected"
              >
                Back to the list
              </button>
            </p>
          )}
        </div>
        {(error ?? collected.error) && (
          <p role="alert" className="px-5 pt-3 text-red-400">
            {error ?? collected.error}
          </p>
        )}
        {imports
          .filter(({ status }) => status === "running")
          .map((item) => (
            <ImportProgress key={item.id} item={item} />
          ))}
        <MissingNotice
          count={missing}
          open={place.view === "missing"}
          importing={running}
          onShow={() => {
            setFilters({ ...NO_FILTERS, place: { view: "missing" } });
          }}
          onClose={() => {
            change({ place: { view: "all" } });
          }}
          onChoose={(choice) => void run(() => startChosen(choice))}
        />
        <AnalysisBar analysis={tagging.analysis} error={tagging.error} onChange={tagging.update} />
        {/* A new key starts a fresh list: for each search or filter, when an import starts, when it
            has found its first sounds, and when it ends. Old answers are then never shown. */}
        {place.view === "collections" && place.id === null ? (
          <p className="px-5 py-10 text-soft">
            Collections keep sounds together, for a track or a mood. Make your first one above.
          </p>
        ) : (
          <SampleList
            key={`${libraryVersion}/${query}`}
            filters={query}
            projectBpm={projectBpm(project)}
            analyzed={analyzed}
            tags={tags}
            collections={collected.collections ?? []}
            onCollect={async () => {
              await collected.refresh();
              setChanges((count) => count + 1);
            }}
            onChanged={() => {
              setChanges((count) => count + 1);
            }}
            onRemoved={() => {
              setRemoved((count) => count + 1);
            }}
            onFindSimilar={({ id, filename }) => {
              change({ similar: { id, filename }, search: "", description: null });
            }}
          >
            <NoMatches filters={settled} onChange={setFilters} />
          </SampleList>
        )}
      </main>
    </div>
  );
}
