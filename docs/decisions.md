# Decisions

Newest last. Each entry has the date, the decision and the reason.

## 2026-12-24: Section 2 defaults confirmed

The master plan's defaults stand: a local, single-user Tauri desktop app for Windows, for personal non-commercial use, at $0 cost. The target is FL Studio 2026.2. It should work on most Windows PCs, not only the development machine (Intel i5-8400, AMD RX 6700 XT, 32 GB RAM). CUDA and MPS do not support that graphics card, so analysis has to be usable on the CPU.

## 2026-12-24: Libraries above 50,000 sounds are fine

The one-time sound collector may take the library past the 50,000 sounds in the plan. Search is still measured before anything is redesigned for size.

## 2026-12-24: MIT license for the code

It is short, permissive, and compatible with the planned dependencies. Sounds keep their own licenses.

## 2026-12-24: Phase 1 starts before Phase 0 finishes

Drag-and-drop (0.1) and tagging quality (0.2) are still being tested. Phase 1 leaves out the Tauri shell and the tagging model, so neither result should force a redesign of it.

## 2026-12-24: Task 0.1 passed, keep Tauri and `tauri-plugin-drag`

Dragging a real WAV from a minimal Tauri 2.13.1 window with `tauri-plugin-drag` 2.2.0 "worked perfectly" in the owner's test. The steps were drops on the FL Studio 2026.2 channel rack, playlist and a sampler channel, Esc during a drag, and reopening a saved project. Results were not reported per step, and the Windows version was not stated.

An automated check on a GitHub Windows machine also landed the correct file on a plain drop target, and Esc cancelled a drag.

Known risk: the plugin has an open report of rare Windows drags that never end and freeze the app (https://github.com/crabnebula-dev/drag-rs/issues/94). Recheck it in Tasks 2.5 and 6.4.

The test code is in commit 36d6bd8, in pull request 1.

## 2026-12-24: One sound can have several locations and sources

The plan's `samples` table held one path and one source, but it also says a duplicate must keep both files' attribution. `sample_locations` and `sample_sources` hold them instead. "Missing" is recorded per location, not as a sample status, so losing one copy does not hide the other or forget that the sound was analyzed.

## 2026-12-24: Plain SQL migrations

Numbered SQL files and a short function that applies them replace a migration library. The app has one SQLite database, so a dependency adds little.

## 2026-12-24: How Phase 4 search differs from the plan

- The speed limits are measured with 80,000 sounds instead of 50,000, because the sound collector can fetch that many.
- The numbers beside each filter load in their own request, with a 300 ms limit. The list itself keeps the plan's 100 ms.
- Mood words such as "dusty" sort by closeness to the AI model's idea of the word. They are not yes/no tags, which would hide good sounds whenever the model is wrong.
