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
    <main className="flex h-screen flex-col bg-neutral-900 text-neutral-100">
      <header className="flex items-center gap-6 px-4 py-3">
        <h1 className="text-lg font-semibold">Sample Library</h1>
        <input
          type="search"
          aria-label="Search by file name"
          placeholder="Search by file name"
          value={search}
          onChange={(event) => {
            setSearch(event.target.value);
          }}
          className="min-w-0 flex-1 rounded bg-neutral-800 px-3 py-1.5"
        />
      </header>
      {error && (
        <p role="alert" className="px-4 pb-2 text-red-400">
          {error}
        </p>
      )}
      <ImportPanel
        imports={imports}
        running={running}
        onChange={async () => {
          await refresh();
          setImportsStarted((count) => count + 1);
        }}
      />
      <AnalysisBar analysis={tagging.analysis} error={tagging.error} onChange={tagging.update} />
      <SampleList key={listKey} query={query} analyzed={tagging.analysis?.analyzed ?? 0} />
    </main>
  );
}
