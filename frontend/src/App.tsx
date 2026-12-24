import { useDeferredValue, useState } from "react";
import { AnalysisBar } from "./analysis/AnalysisBar";
import { useAnalysis } from "./analysis/useAnalysis";
import { ImportPanel } from "./imports/ImportPanel";
import { useImports } from "./imports/useImports";
import { KindList } from "./samples/KindList";
import { kindFilters, type PickedKind } from "./samples/kinds";
import { SampleList } from "./samples/SampleList";
import { useKindCounts } from "./samples/useKindCounts";

export function App() {
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState<PickedKind | null>(null);
  const query = useDeferredValue(search.trim());
  const { imports, running, error, refresh } = useImports();
  const tagging = useAnalysis(running);
  const [importsStarted, setImportsStarted] = useState(0);
  const hasNewSounds = imports.some((item) => item.status === "running" && item.files_added > 0);
  const libraryVersion = [importsStarted, running, hasNewSounds].join("/");
  const filters = new URLSearchParams([
    ...(query ? [["q", query]] : []),
    ...(kind ? kindFilters(kind) : []),
  ]).toString();
  const analyzed = tagging.analysis?.analyzed ?? 0;
  const counts = useKindCounts(query, `${libraryVersion}/${String(analyzed)}`);

  return (
    <div className="flex h-screen">
      <aside className="flex w-56 shrink-0 flex-col bg-sidebar px-2.5 pb-3.5">
        <h1 className="px-3 pt-5.5 pb-3.5 text-lg font-bold">Sample Library</h1>
        <KindList counts={counts} picked={kind} onPick={setKind} />
        <div className="mt-3">
          <ImportPanel
            imports={imports}
            running={running}
            onChange={async () => {
              await refresh();
              setImportsStarted((count) => count + 1);
            }}
          />
        </div>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        <div className="px-5 pt-3.5">
          <input
            type="search"
            aria-label="Search"
            placeholder="Search names, tags and authors"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
            }}
            className="h-11.5 w-full rounded-xl bg-field px-4 text-lg placeholder:text-dim"
          />
        </div>
        {error && (
          <p role="alert" className="px-5 pt-3 text-red-400">
            {error}
          </p>
        )}
        <AnalysisBar analysis={tagging.analysis} error={tagging.error} onChange={tagging.update} />
        {/* A new key starts a fresh list: for each search or filter, when an import starts, when it
            has found its first sounds, and when it ends. Old answers are then never shown. */}
        <SampleList key={`${libraryVersion}/${filters}`} filters={filters} analyzed={analyzed} />
      </main>
    </div>
  );
}
