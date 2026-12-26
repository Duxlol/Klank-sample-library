import { useState } from "react";
import { errorMessage, fetchFailures, type ImportFailure } from "../api/client";
import { plural, translateMessage } from "../language";

export function FailureList({ importId, count }: { importId: number; count: number }) {
  const [failures, setFailures] = useState<ImportFailure[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    fetchFailures(importId)
      .then(setFailures)
      .catch((reason: unknown) => {
        setError(errorMessage(reason));
      });
  };

  return (
    <details
      className="text-sm text-amber-400"
      onToggle={(event) => {
        if (event.currentTarget.open) load();
      }}
    >
      <summary>{plural(count, "1 problem", "{count} problems")}</summary>
      {error && <p>{error}</p>}
      <ul className="break-words text-dim">
        {failures.map((failure) => (
          <li key={failure.filepath}>
            {failure.filepath}: {translateMessage(failure.error)}
          </li>
        ))}
      </ul>
    </details>
  );
}
