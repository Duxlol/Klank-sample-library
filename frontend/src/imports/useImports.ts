import { useCallback, useEffect, useState } from "react";
import { errorMessage, fetchImports, type Import } from "../api/client";

const POLL_MS = 500;

/** Keeps the imported folders up to date while one of them is being read. */
export function useImports() {
  const [imports, setImports] = useState<Import[]>([]);
  const [error, setError] = useState<string | null>(null);
  const running = imports.some((item) => item.status === "running");

  const refresh = useCallback(async () => {
    try {
      setImports(await fetchImports());
      setError(null);
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }, []);

  useEffect(() => {
    const first = setTimeout(() => void refresh(), 0);
    return () => {
      clearTimeout(first);
    };
  }, [refresh]);

  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => void refresh(), POLL_MS);
    return () => {
      clearInterval(timer);
    };
  }, [running, refresh]);

  return { imports, running, error, refresh };
}
