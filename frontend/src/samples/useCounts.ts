import { useEffect, useState } from "react";
import { fetchCounts, fetchTagCounts, type FilterCounts, type OptionCount } from "../api/client";

/** Counts the sounds behind each filter option. A new version counts them again. */
export function useCounts(query: string, version: string) {
  const [counts, setCounts] = useState<FilterCounts | null>(null);
  const [tags, setTags] = useState<OptionCount[]>([]);

  useEffect(() => {
    const request = new AbortController();
    // The list reports the same problem. Old numbers would be wrong.
    fetchCounts(query, request.signal)
      .then(setCounts)
      .catch(() => {
        if (!request.signal.aborted) setCounts(null);
      });
    fetchTagCounts(query, request.signal)
      .then(setTags)
      .catch(() => {
        if (!request.signal.aborted) setTags([]);
      });
    return () => {
      request.abort();
    };
  }, [query, version]);

  return { counts, tags };
}
