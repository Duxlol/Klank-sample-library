import { useEffect, useState } from "react";
import { type Credit, fetchCredits, type Sample } from "../api/client";

export function SampleDetails({ sample, playFailed }: { sample: Sample; playFailed: boolean }) {
  const [license, setLicense] = useState("");

  useEffect(() => {
    const request = new AbortController();
    fetchCredits(sample.id, request.signal)
      .then((credits) => {
        setLicense(credits.length > 0 ? credits.map(describe).join(" · ") : "License unknown");
      })
      .catch(() => {
        if (!request.signal.aborted) setLicense("The license could not be loaded");
      });
    return () => {
      request.abort();
    };
  }, [sample.id]);

  return (
    <footer className="border-t border-neutral-700 px-4 py-2 text-sm">
      {playFailed && <p className="text-red-400">This sound could not be played.</p>}
      <p className="truncate text-neutral-300">{sample.filepath}</p>
      <p className="truncate text-neutral-400">{license}</p>
    </footer>
  );
}

function describe(credit: Credit): string {
  return `“${credit.title ?? "Untitled"}” by ${credit.author ?? "unknown"}, ${credit.license_id}`;
}
