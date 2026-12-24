import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage, fetchSamples, type Sample } from "../api/client";

const PAGE_SIZE = 100;

/**
 * Loads the sounds that pass the filters, one page at a time as the list scrolls.
 * A new version loads them again, and the old ones stay visible until then.
 */
export function useSamplePages(filters: string, version: number) {
  const [total, setTotal] = useState<number | null>(null);
  const [notCompared, setNotCompared] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [pages, setPages] = useState<ReadonlyMap<number, Sample[]>>(new Map());
  const requested = useRef(new Set<number>());
  const lifetime = useRef<AbortController | null>(null);

  const loadPage = useCallback(
    (page: number) => {
      const signal = lifetime.current?.signal;
      if (!signal || requested.current.has(page)) return;
      requested.current.add(page);
      fetchSamples(filters, PAGE_SIZE, page * PAGE_SIZE, signal)
        .then((result) => {
          setError(null);
          setTotal(result.total);
          setNotCompared(result.not_analyzed ?? 0);
          setPages((loaded) => new Map(loaded).set(page, result.items));
        })
        .catch((reason: unknown) => {
          if (signal.aborted) return;
          requested.current.delete(page);
          setError(errorMessage(reason));
        });
    },
    [filters],
  );

  useEffect(() => {
    const controller = new AbortController();
    const requestedPages = requested.current;
    lifetime.current = controller;
    loadPage(0);
    return () => {
      controller.abort();
      requestedPages.clear();
    };
  }, [loadPage, version]);

  const sampleAt = (index: number): Sample | undefined =>
    pages.get(Math.floor(index / PAGE_SIZE))?.[index % PAGE_SIZE];

  const loadRange = useCallback(
    (first: number, last: number) => {
      for (let page = Math.floor(first / PAGE_SIZE); page <= Math.floor(last / PAGE_SIZE); page++) {
        loadPage(page);
      }
    },
    [loadPage],
  );

  /** Show a sound's new values in its place, even if the filters no longer fit it. */
  const replace = useCallback((changed: Sample) => {
    setPages((loaded) => {
      const swap = (item: Sample) => (item.id === changed.id ? changed : item);
      return new Map([...loaded].map(([page, items]) => [page, items.map(swap)]));
    });
  }, []);

  return { total, notCompared, error, sampleAt, loadRange, replace };
}
