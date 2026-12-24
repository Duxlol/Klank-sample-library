import { useDeferredValue, useState } from "react";
import { AnalysisBar } from "./analysis/AnalysisBar";
import { useAnalysis } from "./analysis/useAnalysis";
import { ImportPanel } from "./imports/ImportPanel";
import { useImports } from "./imports/useImports";
import { SampleList } from "./samples/SampleList";

export function App() {
  const [search, setSearch] = useState("");
  const query = useDeferredValue(search.trim());
  const { imports, running, error, refresh } = useImports();
  const tagging = useAnalysis(running);
  const [importsStarted, setImportsStarted] = useState(0);
  const hasNewSounds = imports.some((item) => item.status === "running" && item.files_added > 0);
  // A new key starts a fresh list: for each search, when an import starts, when it has found its
  // first sounds, and when it ends. Answers to an earlier search are then never shown.
  const listKey = [query, importsStarted, running, hasNewSounds].join("/");

  return (
    <div className="flex h-screen">
      <aside className="flex w-56 shrink-0 flex-col bg-sidebar px-2.5 pb-3.5">
        <h1 className="px-3 pt-5.5 pb-3.5 text-lg font-bold">Sample Library</h1>
        <div className="mt-auto min-h-0">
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
        <SampleList key={listKey} query={query} analyzed={tagging.analysis?.analyzed ?? 0} />
      </main>
    </div>
  );
}
