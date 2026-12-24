import { useEffect, useState } from "react";

/** The value once it has stopped changing for a moment, so that typing does not send every letter. */
export function useDebounced(value: string, milliseconds: number): string {
  const [settled, setSettled] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSettled(value);
    }, milliseconds);
    return () => {
      clearTimeout(timer);
    };
  }, [value, milliseconds]);

  return settled;
}
