import { Channel, invoke } from "@tauri-apps/api/core";
import { makeMatchedCopy, type Sample } from "../api/client";
import { findFlStudioFolder } from "../collections/flStudioFolderChoice";
import type { Match } from "../project/match";
import { kindColor } from "./kinds";

let lastDragged: string | null = null;
let droppedInside = false;

/** Whether these files are the sound that was last dragged out of this window. */
export function isOwnDrag(paths: string[]): boolean {
  return paths.length === 1 && paths[0] === lastDragged;
}

/** The dragged sound was let go over this window, so it was not used anywhere. */
export function ownDragDroppedInside() {
  droppedInside = true;
}

/** Makes a copy of a loop that fits the project, and drags that instead of the original. */
export async function dragMatched(
  sample: Sample,
  { speed, semitones }: Match,
  onDropped: () => void,
): Promise<void> {
  let released = false as boolean;
  const onRelease = () => {
    released = true;
  };
  window.addEventListener("mouseup", onRelease);
  try {
    const folder = await findFlStudioFolder();
    const copy = await makeMatchedCopy(sample.id, speed, semitones, folder);
    // Windows would drop the file right away, wherever the mouse is now.
    if (released) throw new Error("it was let go before its copy was ready. Drag it once more.");
    await dragFile(sample, onDropped, copy);
  } finally {
    window.removeEventListener("mouseup", onRelease);
  }
}

/**
 * Drags a file out of the window, as File Explorer would: the original, or a copy of it.
 * Calls onDropped when it lands in another program.
 */
export function dragFile(
  sample: Sample,
  onDropped: () => void,
  path = sample.filepath,
): Promise<void> {
  lastDragged = path;
  droppedInside = false;
  return invoke("plugin:drag|start_drag", {
    item: [path],
    image: drawLabel(sample, path),
    // It cannot tell which program took the file.
    onEvent: new Channel<{ result: "Dropped" | "Cancel" }>(({ result }) => {
      if (result === "Dropped" && !droppedInside) onDropped();
    }),
  });
}

/** The picture under the mouse while dragging. */
function drawLabel(sample: Sample, path: string): string {
  const canvas = document.createElement("canvas");
  canvas.width = 240;
  canvas.height = 28;
  const context = canvas.getContext("2d");
  if (context) {
    context.fillStyle = kindColor(sample.category);
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = "#211c2b";
    context.font = "13px Segoe UI";
    context.fillText(path.split(/[\\/]/).at(-1) ?? sample.filename, 10, 19);
  }
  return canvas.toDataURL("image/png");
}
