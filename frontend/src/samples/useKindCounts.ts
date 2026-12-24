import { useEffect, useState } from "react";
import { fetchCounts, type FilterCounts } from "../api/client";

/** Counts the sounds of each kind that match the search. A new version counts them again. */
export function useKindCounts(search: string, version: string): FilterCounts | null {
  const [counts, setCounts] = useState<FilterCounts | null>(null);

  useEffect(() => {
    const request = new AbortController();
    fetchCounts(search, request.signal)
      .then(setCounts)
      .catch(() => {
        // The list reports the same problem. Old numbers would be wrong.
        if (!request.signal.aborted) setCounts(null);
      });
    return () => {
      request.abort();
    };
  }, [search, version]);

  return counts;
}
