import { useCallback, useEffect, useState } from "react";
import { type Collection, errorMessage, fetchCollections } from "../api/client";

/** Every collection with its number of sounds. A new version loads them again. */
export function useCollections(version: string) {
  const [collections, setCollections] = useState<Collection[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setCollections(await fetchCollections());
      setError(null);
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- sets the state after an answer
    void refresh();
  }, [refresh, version]);

  return { collections, error, refresh };
}
