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
