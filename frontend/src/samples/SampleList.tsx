import { useVirtualizer } from "@tanstack/react-virtual";
import { type ReactNode, useEffect, useEffectEvent, useRef, useState } from "react";
import {
  correctSample,
  errorMessage,
  fetchSamples,
  type OptionCount,
  type Sample,
} from "../api/client";
import { dragFile } from "./dragFile";
import { ListHeader } from "./ListHeader";
import { PlayerBar } from "./PlayerBar";
import { SampleRow } from "./SampleRow";
import { TagEditor } from "./TagEditor";
import { usePlayer } from "./usePlayer";
import { useSamplePages } from "./useSamplePages";

const ROW_HEIGHT = 42;
// Enough rows that holding an arrow key does not outrun the loading.
const LOAD_AHEAD = 50;

interface Props {
  filters: string;
  /** How many sounds have tags. The list loads its sounds again when this changes. */
  analyzed: number;
  /** Shown when no sound passes the filters. */
  children: ReactNode;
  /** The most common tags, for the tag editor. */
  tags: OptionCount[];
  onCorrected: () => void;
  onFindSimilar: (sample: Sample) => void;
}

export function SampleList({
  filters,
  analyzed,
  children,
  tags,
  onCorrected,
  onFindSimilar,
}: Props) {
  const { total, notCompared, error, sampleAt, loadRange, replace } = useSamplePages(
    filters,
    analyzed,
  );
  const [selected, setSelected] = useState<number | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const player = usePlayer();
  const scroller = useRef<HTMLDivElement>(null);
  // eslint-disable-next-line react-hooks/incompatible-library -- the app does not use React Compiler
  const virtualizer = useVirtualizer({
    count: total ?? 0,
    getScrollElement: () => scroller.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 10,
  });
  const rows = virtualizer.getVirtualItems();
  const first = rows.at(0)?.index;
  const last = rows.at(-1)?.index;

  useEffect(() => {
    if (first === undefined || last === undefined || !total) return;
    loadRange(Math.max(first - LOAD_AHEAD, 0), Math.min(last + LOAD_AHEAD, total - 1));
  }, [first, last, total, loadRange, analyzed]);

  // The editor takes room from the list, which must not hide the sound being edited.
  const listHeight = virtualizer.scrollRect?.height;
  useEffect(() => {
    if (editing && selected !== null) virtualizer.scrollToIndex(selected);
  }, [editing, selected, listHeight, virtualizer]);

  const select = (index: number) => {
    const sample = sampleAt(index);
    // Still loading. The next key press tries again.
    if (!sample) return;
    if (index !== selected) setEditing(false);
    setSelected(index);
    virtualizer.scrollToIndex(index);
    if (sample.is_missing) player.stop();
    else player.play(sample.id);
  };

  const drag = (index: number) => {
    const sample = sampleAt(index);
    if (!sample) return;
    setProblem(null);
    dragFile(sample).catch((reason: unknown) => {
      setProblem(`The sound could not be dragged: ${errorMessage(reason)}`);
    });
  };

  const showCorrected = (sample: Sample) => {
    replace(sample);
    onCorrected();
  };

  const confirmKind = ({ id, category, sub_category }: Sample) => {
    setProblem(null);
    correctSample(id, { category, sub_category })
      .then(showCorrected)
      .catch((reason: unknown) => {
        setProblem(`The kind could not be saved: ${errorMessage(reason)}`);
      });
  };

  const findSimilar = (sample: Sample) => {
    setProblem(null);
    // Asked first, so that the list stays when this sound cannot be compared yet.
    fetchSamples(`similar=${String(sample.id)}`, 1, 0, new AbortController().signal)
      .then(() => {
        onFindSimilar(sample);
      })
      .catch((reason: unknown) => {
        setProblem(`Similar sounds could not be found: ${errorMessage(reason)}`);
      });
  };

  const handleKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.ctrlKey || event.altKey || event.metaKey) return;
    if (event.key === "Escape") {
      event.preventDefault();
      setEditing(false);
      scroller.current?.focus();
      return;
    }
    // The arrow keys choose in a menu, and must not leave a half-finished edit.
    if (!total || editing || event.target instanceof HTMLSelectElement) return;
    if (event.key === "ArrowDown") {
      select(selected === null ? 0 : Math.min(selected + 1, total - 1));
    } else if (event.key === "ArrowUp") {
      select(Math.max((selected ?? 0) - 1, 0));
    } else if (event.key === " " && !isControl(event.target) && selected !== null) {
      select(selected);
    } else {
      return;
    }
    event.preventDefault();
    // Otherwise the next Space would press the button that was clicked last, not replay the sound.
    if (document.activeElement instanceof HTMLButtonElement) scroller.current?.focus();
  });

  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      handleKey(event);
    };
    window.addEventListener("keydown", listener);
    return () => {
      window.removeEventListener("keydown", listener);
    };
  }, []);

  const selectedSample = selected === null ? undefined : sampleAt(selected);
  return (
    <>
      <p role="status" className="px-5 py-3 text-sm text-soft">
        {error ?? problem ?? summary(total, notCompared, filters)}
      </p>
      {total !== 0 && <ListHeader />}
      <div
        ref={scroller}
        role="listbox"
        aria-label="Sounds"
        tabIndex={0}
        className="min-h-0 flex-1 overflow-y-auto outline-none [scrollbar-gutter:stable]"
      >
        {total === 0 && filters && children}
        <div className="relative" style={{ height: virtualizer.getTotalSize() }}>
          {rows.map((row) => (
            <div
              key={row.key}
              className="absolute inset-x-0"
              style={{ height: row.size, transform: `translateY(${String(row.start)}px)` }}
            >
              <SampleRow
                sample={sampleAt(row.index)}
                selected={row.index === selected}
                progress={player.progress}
                onSelect={() => {
                  select(row.index);
                }}
                onDrag={() => {
                  drag(row.index);
                }}
              />
            </div>
          ))}
        </div>
      </div>
      {selectedSample && editing && (
        <TagEditor
          key={`editor ${String(selectedSample.id)}`}
          sampleId={selectedSample.id}
          tags={tags}
          onSaved={showCorrected}
          onClose={() => {
            setEditing(false);
            scroller.current?.focus();
          }}
        />
      )}
      {selectedSample && (
        <PlayerBar
          key={selectedSample.id}
          sample={selectedSample}
          player={player}
          onDrag={() => {
            if (selected !== null) drag(selected);
          }}
          onFindSimilar={() => {
            findSimilar(selectedSample);
          }}
          onEdit={() => {
            setEditing(!editing);
          }}
          onConfirmKind={() => {
            confirmKind(selectedSample);
          }}
        />
      )}
    </>
  );
}

function isControl(target: EventTarget | null): boolean {
  return target instanceof Element && target.closest("input, button, summary") !== null;
}

function summary(total: number | null, notCompared: number, filters: string): string {
  if (total === null) return "Loading…";
  if (total === 0 && !filters) return "Add a folder to begin.";
  const sounds = total === 1 ? "1 sound" : `${total.toLocaleString("en")} sounds`;
  const params = new URLSearchParams(filters);
  const description = params.get("description");
  let order = "";
  if (params.has("similar")) order = ", the closest first";
  else if (description) order = `, best matches for “${description}” first`;
  const missing =
    notCompared > 0 ? `. ${notCompared.toLocaleString("en")} more could not be compared yet.` : "";
  return sounds + order + missing;
}
