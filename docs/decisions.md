# Decisions

Newest last. Each entry has the date, the decision and the reason.

## 2026-12-24: Task 0.1 passed, keep Tauri and `tauri-plugin-drag`

Dragging a real WAV from a minimal Tauri 2.13.1 window with `tauri-plugin-drag` 2.2.0 "worked perfectly" in the owner's test. The steps were drops on the FL Studio 2026.2 channel rack, playlist and a sampler channel, Esc during a drag, and reopening a saved project. Results were not reported per step, and the Windows version was not stated.

An automated check on a GitHub Windows machine also landed the correct file on a plain drop target, and Esc cancelled a drag.

Known risk: the plugin has an open report of rare Windows drags that never end and freeze the app (https://github.com/crabnebula-dev/drag-rs/issues/94). Recheck it in Tasks 2.5 and 6.4.

The test code is in commit 36d6bd8, in pull request 1.
