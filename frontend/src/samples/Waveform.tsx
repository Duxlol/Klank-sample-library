import { useEffect, useRef, useState } from "react";
import { fetchWaveform } from "../api/client";

const WIDTH = 200;
const HEIGHT = 32;
// Rows that only fly past while scrolling should not each ask for a waveform.
const LOAD_DELAY_MS = 80;

const loaded = new Map<number, Uint8Array>();

export function Waveform({ sampleId }: { sampleId: number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const show = (peaks: Uint8Array) => {
      if (canvas.current) draw(canvas.current, peaks);
    };
    const known = loaded.get(sampleId);
    if (known) {
      show(known);
      return;
    }
    let left = false;
    const timer = setTimeout(() => {
      fetchWaveform(sampleId)
        .then((peaks) => {
          loaded.set(sampleId, peaks);
          if (!left) show(peaks);
        })
        .catch(() => {
          if (!left) setFailed(true);
        });
    }, LOAD_DELAY_MS);
    return () => {
      left = true;
      clearTimeout(timer);
    };
  }, [sampleId]);

  if (failed) return <span className="text-xs text-red-400">Can’t be read</span>;
  return <canvas ref={canvas} className="h-8 w-full" aria-hidden />;
}

function draw(canvas: HTMLCanvasElement, peaks: Uint8Array) {
  const scale = window.devicePixelRatio;
  canvas.width = WIDTH * scale;
  canvas.height = HEIGHT * scale;
  const context = canvas.getContext("2d");
  if (!context) return;
  context.fillStyle = "#a3a3a3";
  // Quiet sounds are drawn as tall as loud ones, so their shape is still visible.
  const loudest = Math.max(1, ...peaks);
  const barWidth = canvas.width / peaks.length;
  peaks.forEach((peak, index) => {
    const height = Math.max(scale, (peak / loudest) * canvas.height);
    context.fillRect(index * barWidth, (canvas.height - height) / 2, barWidth, height);
  });
}
