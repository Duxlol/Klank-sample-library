const { invoke, Channel } = window.__TAURI__.core;

const tile = document.getElementById("tile");
const log = document.getElementById("log");

function addLog(text) {
  const line = document.createElement("li");
  line.textContent = `${new Date().toLocaleTimeString()} ${text}`;
  log.prepend(line);
}

function drawPreview() {
  const canvas = document.createElement("canvas");
  canvas.width = 120;
  canvas.height = 28;
  const context = canvas.getContext("2d");
  context.fillStyle = "#ff9632";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#1d2027";
  context.font = "13px Segoe UI";
  context.fillText("drag-test.wav", 12, 19);
  return canvas.toDataURL("image/png");
}

async function setUp() {
  const wavPath = await invoke("test_wav_path");
  const image = drawPreview();
  document.getElementById("path").textContent = wavPath;

  tile.addEventListener("dragstart", (event) => {
    // Cancel the browser's own drag, which cannot carry a real file.
    event.preventDefault();

    const onEvent = new Channel();
    // "Dropped" only means the button was released, not that the target took the file.
    onEvent.onmessage = ({ result }) =>
      addLog(result === "Dropped" ? "Released" : "Cancelled");

    invoke("plugin:drag|start_drag", { item: [wavPath], image, onEvent }).catch(
      (error) => addLog(`Failed: ${error}`),
    );
  });
}

setUp().catch((error) => addLog(`Failed: ${error}`));
