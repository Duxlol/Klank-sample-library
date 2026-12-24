import { useEffect, useRef, useState } from "react";
import { fetchWaveform } from "../api/client";

// Rows that only fly past while scrolling should not each ask for a waveform.
const LOAD_DELAY_MS = 80;

const loaded = new Map<number, Uint8Array>();

export function Waveform({ sampleId, color }: { sampleId: number; color: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const show = (peaks: Uint8Array) => {
      if (canvas.current) draw(canvas.current, peaks, color);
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
  }, [sampleId, color]);

  if (failed) return <span className="text-xs text-red-400">Can’t be read</span>;
  return <canvas ref={canvas} className="block size-full" aria-hidden />;
}

function draw(canvas: HTMLCanvasElement, peaks: Uint8Array, color: string) {
  const scale = window.devicePixelRatio;
  canvas.width = canvas.clientWidth * scale;
  canvas.height = canvas.clientHeight * scale;
  const context = canvas.getContext("2d");
  if (!context) return;
  context.fillStyle = color;
  // Quiet sounds are drawn as tall as loud ones, so their shape is still visible.
  const loudest = Math.max(1, ...peaks);
  const barWidth = canvas.width / peaks.length;
  peaks.forEach((peak, index) => {
    const height = Math.max(scale, (peak / loudest) * canvas.height);
    // Whole pixels, so that no gaps show between the bars.
    const left = Math.floor(index * barWidth);
    const right = Math.ceil((index + 1) * barWidth);
    context.fillRect(left, (canvas.height - height) / 2, right - left, height);
  });
}
