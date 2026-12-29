import { useEffect, useEffectEvent, useRef } from "react";
import type { Sample } from "../api/client";

/** How far the mouse moves before a press becomes a drag, in pixels. */
const DRAG_DISTANCE = 4;

/**
 * Starts a drag of the sound that was pressed.
 *
 * The browser's own drags look again at what is under the mouse once it moves. By then, the bar
 * that opens for the pressed sound can cover the last rows, and nothing would be dragged.
 *
 * These are mouse events, because on a Mac the first "pointerdown" after a drag never comes:
 * https://bugs.webkit.org/show_bug.cgi?id=223594
 */
export function useRowDrag(onDrag: (sample: Sample) => void) {
  const pressed = useRef<{ sample: Sample; x: number; y: number } | null>(null);

  const move = useEffectEvent(({ buttons, clientX, clientY }: MouseEvent) => {
    if (!pressed.current) return;
    const { sample, x, y } = pressed.current;
    // The page does not hear about a button that is let go during a drag.
    const isHeld = (buttons & 1) === 1;
    if (isHeld && Math.hypot(clientX - x, clientY - y) < DRAG_DISTANCE) return;
    pressed.current = null;
    if (isHeld) onDrag(sample);
  });

  useEffect(() => {
    const listener = (event: MouseEvent) => {
      move(event);
    };
    window.addEventListener("mousemove", listener);
    return () => {
      window.removeEventListener("mousemove", listener);
    };
  }, []);

  return (sample: Sample, event: MouseEvent) => {
    if (event.button !== 0) return;
    pressed.current = { sample, x: event.clientX, y: event.clientY };
  };
}
