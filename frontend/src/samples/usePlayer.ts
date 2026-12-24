import { useCallback, useEffect, useRef, useState } from "react";
import { audioUrl, type Sample } from "../api/client";

export interface Player {
  /** Play a sound from its start. Whatever was playing stops at once. */
  play: (sample: Sample) => void;
  stop: () => void;
  /** How much has been played, from 0 to 1. */
  progress: () => number;
  playing: boolean;
  failed: boolean;
}

// Loud enough to judge a sound, and most samples are louder. A player can only turn sounds down.
const TARGET_LOUDNESS = -18;
// About that of a usual sample, so that a sound without a measurement does not stand out.
const UNKNOWN_LOUDNESS = -12;

/** The volume, from 0 to 1, that makes loud sounds about as loud as the others. */
function evenVolume(loudness: number | null): number {
  const tooLoud = (loudness ?? UNKNOWN_LOUDNESS) - TARGET_LOUDNESS;
  return Math.min(1, 10 ** (-tooLoud / 20));
}

export function usePlayer(): Player {
  const element = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);

  const stop = useCallback(() => {
    element.current?.pause();
  }, []);

  const play = useCallback(({ id, loudness }: Sample) => {
    const audio = (element.current ??= new Audio());
    audio.onplay = () => {
      setPlaying(true);
    };
    // Also fires when the sound ends.
    audio.onpause = () => {
      setPlaying(false);
    };
    const url = audioUrl(id);
    setFailed(false);
    audio.volume = evenVolume(loudness);
    if (audio.getAttribute("src") === url && !audio.error) {
      audio.currentTime = 0;
    } else {
      audio.src = url;
    }
    audio.play().catch((reason: unknown) => {
      // Moving to the next sound interrupts this one, which is not a failure.
      const interrupted = reason instanceof DOMException && reason.name === "AbortError";
      if (interrupted) return;
      setPlaying(false);
      setFailed(true);
    });
  }, []);

  const progress = useCallback(() => {
    const audio = element.current;
    return audio && audio.duration > 0 ? audio.currentTime / audio.duration : 0;
  }, []);

  useEffect(() => stop, [stop]);

  return { play, stop, progress, playing, failed };
}
