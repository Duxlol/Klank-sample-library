import { Channel, invoke } from "@tauri-apps/api/core";
import type { Sample } from "../api/client";
import { kindColor } from "./kinds";

/** Drags the original file out of the window, as File Explorer would. */
export function dragFile(sample: Sample): Promise<void> {
  return invoke("plugin:drag|start_drag", {
    item: [sample.filepath],
    image: drawLabel(sample),
    // The plugin requires it. It cannot tell whether FL Studio took the file, so we don't use it.
    onEvent: new Channel(),
  });
}

/** The picture under the mouse while dragging. */
function drawLabel(sample: Sample): string {
  const canvas = document.createElement("canvas");
  canvas.width = 240;
  canvas.height = 28;
  const context = canvas.getContext("2d");
  if (context) {
    context.fillStyle = kindColor(sample.category);
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = "#211c2b";
    context.font = "13px Segoe UI";
    context.fillText(sample.filename, 10, 19);
  }
  return canvas.toDataURL("image/png");
}
