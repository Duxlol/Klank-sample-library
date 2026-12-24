import { Channel, invoke } from "@tauri-apps/api/core";
import type { Sample } from "../api/client";

/** Drags the original file out of the window, as File Explorer would. */
export function dragFile(sample: Sample): Promise<void> {
  return invoke("plugin:drag|start_drag", {
    item: [sample.filepath],
    image: drawLabel(sample.filename),
    // The plugin requires it. It cannot tell whether FL Studio took the file, so we don't use it.
    onEvent: new Channel(),
  });
}

/** The picture under the mouse while dragging. */
function drawLabel(filename: string): string {
  const canvas = document.createElement("canvas");
  canvas.width = 240;
  canvas.height = 28;
  const context = canvas.getContext("2d");
  if (context) {
    context.fillStyle = "#fb923c";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = "#171717";
    context.font = "13px Segoe UI";
    context.fillText(filename, 10, 19);
  }
  return canvas.toDataURL("image/png");
}
