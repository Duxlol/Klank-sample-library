import { useEffect, useRef } from "react";

export function Playhead({ progress }: { progress: () => number }) {
  const line = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let frame = 0;
    const move = () => {
      if (line.current) line.current.style.left = `${String(progress() * 100)}%`;
      frame = requestAnimationFrame(move);
    };
    move();
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [progress]);

  return <div ref={line} className="absolute inset-y-0 w-px bg-orange-400" />;
}
