import { useEffect, useState } from "react";
import { fetchSamples } from "../api/client";

/** How many sounds had no file at their last import. A new version counts them again. */
export function useMissingCount(version: string): number {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    fetchSamples("missing=true", 1, 0, request.signal)
      .then(({ total }) => {
        setCount(total);
      })
      .catch(() => {
        // The list reports the same problem.
        if (!request.signal.aborted) setCount(0);
      });
    return () => {
      request.abort();
    };
  }, [version]);

  return count;
}
