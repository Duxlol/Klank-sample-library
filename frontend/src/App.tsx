import { useEffect, useState } from "react";

type BackendStatus = "checking" | "connected" | "unreachable";

const STATUS_TEXT: Record<BackendStatus, string> = {
  checking: "Connecting to the backend…",
  connected: "Backend connected",
  unreachable: "The backend is not running",
};

export function App() {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    const request = new AbortController();
    fetch("/api/health", { signal: request.signal })
      .then((response) => {
        setStatus(response.ok ? "connected" : "unreachable");
      })
      .catch(() => {
        if (!request.signal.aborted) setStatus("unreachable");
      });
    return () => {
      request.abort();
    };
  }, []);

  return (
    <main className="min-h-screen bg-neutral-900 p-8 text-neutral-100">
      <h1 className="text-2xl font-semibold">Sample Library</h1>
      <p role="status" className="mt-2 text-neutral-400">
        {STATUS_TEXT[status]}
      </p>
    </main>
  );
}
