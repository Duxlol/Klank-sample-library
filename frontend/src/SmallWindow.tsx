import { getCurrentWindow } from "@tauri-apps/api/window";
import { useEffect, useState } from "react";
import { useFolderDrop } from "./imports/useFolderDrop";
import { ProjectSentence } from "./project/ProjectSentence";
import { projectBpm } from "./project/useProject";
import { toQuery } from "./samples/filters";
import { KindPicker } from "./samples/KindPicker";
import { NoMatches } from "./samples/NoMatches";
import { SampleList } from "./samples/SampleList";
import { SearchBox } from "./samples/SearchBox";
import { SimilarTo } from "./samples/SimilarTo";
import { SmallFilters } from "./samples/SmallFilters";
import { useFilters } from "./samples/useFilters";

/** Stays on top of FL Studio, for finding, playing and dragging a sound. */
export function SmallWindow() {
  const { filters, settled, change, findSimilar, setFilters, changeProject } = useFilters();
  const timesShown = useTimesShown();
  const query = toQuery(settled);
  useFolderDrop(() => {
    // Folders are added in the full window. This only notices sounds that are dropped back here.
  });

  return (
    <div className="flex h-screen flex-col">
      <header className="flex flex-col gap-2.5 bg-sidebar p-3.5">
        {/* A new key puts the cursor in the search box each time the window is shown. */}
        <div className="flex">
          <SearchBox key={timesShown} filters={filters} onChange={change} autoFocus />
        </div>
        <ProjectSentence
          small
          project={filters.project}
          onChange={changeProject}
          fits={filters.fitsProject}
          onFits={(fitsProject) => {
            change({ fitsProject });
          }}
        />
        <KindPicker
          picked={filters.kind}
          onPick={(kind) => {
            change({ kind });
          }}
        />
        <SmallFilters filters={filters} onChange={change} />
        {filters.similar && (
          <SimilarTo
            filename={filters.similar.filename}
            onLeave={() => {
              change({ similar: null });
            }}
          />
        )}
      </header>
      {/* The full window may have added or changed sounds since the last time. */}
      <SampleList
        key={query}
        filters={query}
        analyzed={timesShown}
        projectBpm={projectBpm(filters.project)}
        onFindSimilar={findSimilar}
      >
        <NoMatches filters={settled} onChange={setFilters} />
      </SampleList>
    </div>
  );
}

function useTimesShown(): number {
  const [times, setTimes] = useState(0);

  useEffect(() => {
    const listening = getCurrentWindow().listen("shown", () => {
      setTimes((count) => count + 1);
    });
    return () => {
      void listening.then((stop) => {
        stop();
      });
    };
  }, []);

  return times;
}
