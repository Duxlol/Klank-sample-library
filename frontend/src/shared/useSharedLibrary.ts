import { useCallback, useEffect, useState } from "react";
import {
  errorMessage,
  fetchSharedLibrary,
  type SharedLibraryStatus,
  turnSharedLibrary,
} from "../api/client";
import { formatNumber, t, translateMessage } from "../language";

const POLL_MS = 500;
// The backend looks for new sounds by itself.
const IDLE_POLL_MS = 60_000;
const WORKING = ["downloading", "adding", "removing"];

export interface SharedLibrary {
  /** Null until the backend has answered once. */
  status: SharedLibraryStatus | null;
  problem: string | null;
  turn: (on: boolean) => Promise<void>;
}

/** Whether Klank's shared library is turned on, and how far that is. */
export function useSharedLibrary(): SharedLibrary {
  const [status, setStatus] = useState<SharedLibraryStatus | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const working = status === null || WORKING.includes(status.state);

  const update = useCallback(async (request: Promise<SharedLibraryStatus>) => {
    try {
      setStatus(await request);
      setProblem(null);
    } catch (reason) {
      setProblem(errorMessage(reason));
    }
  }, []);

  useEffect(() => {
    const first = setTimeout(() => void update(fetchSharedLibrary()), 0);
    const timer = setInterval(
      () => void update(fetchSharedLibrary()),
      working ? POLL_MS : IDLE_POLL_MS,
    );
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [working, update]);

  const turn = useCallback((on: boolean) => update(turnSharedLibrary(on)), [update]);
  return {
    status,
    problem: problem ?? (status?.error ? translateMessage(status.error) : null),
    turn,
  };
}

/** Says what is happening now, or null when nothing is. */
export function describeProgress(status: SharedLibraryStatus | null): string | null {
  if (status?.state === "downloading") return t("Downloading the list of Klank’s free library…");
  if (status?.state === "removing") return t("Taking Klank’s free library out…");
  if (status?.state !== "adding") return null;
  return t("Adding Klank’s free library: {done} of {total} sounds", {
    done: formatNumber(status.done),
    total: formatNumber(status.total),
  });
}
