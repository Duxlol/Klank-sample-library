import { useCallback, useEffect, useRef, useState } from "react";
import { audioUrl } from "../api/client";

export interface Player {
  /** Play a sound from its start. Whatever was playing stops at once. */
  play: (sampleId: number) => void;
  stop: () => void;
  /** How much has been played, from 0 to 1. */
  progress: () => number;
  failed: boolean;
}

export function usePlayer(): Player {
  const element = useRef<HTMLAudioElement>(null);
  const [failed, setFailed] = useState(false);

  const stop = useCallback(() => {
    element.current?.pause();
  }, []);

  const play = useCallback((sampleId: number) => {
    const audio = (element.current ??= new Audio());
    const url = audioUrl(sampleId);
    setFailed(false);
    if (audio.getAttribute("src") === url && !audio.error) {
      audio.currentTime = 0;
    } else {
      audio.src = url;
    }
    audio.play().catch((reason: unknown) => {
      // Moving to the next sound interrupts this one, which is not a failure.
      const interrupted = reason instanceof DOMException && reason.name === "AbortError";
      if (!interrupted) setFailed(true);
    });
  }, []);

  const progress = useCallback(() => {
    const audio = element.current;
    return audio && audio.duration > 0 ? audio.currentTime / audio.duration : 0;
  }, []);

  useEffect(() => stop, [stop]);

  return { play, stop, progress, failed };
}
