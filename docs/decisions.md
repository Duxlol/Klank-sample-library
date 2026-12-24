# Decisions

Newest last. Each entry has the date, the decision and the reason.

## 2026-12-24: Task 0.1 passed, keep Tauri and `tauri-plugin-drag`

Dragging a real WAV from a minimal Tauri 2.13.1 window with `tauri-plugin-drag` 2.2.0 "worked perfectly" in the owner's test. The steps were drops on the FL Studio 2026.2 channel rack, playlist and a sampler channel, Esc during a drag, and reopening a saved project. Results were not reported per step, and the Windows version was not stated.

An automated check on a GitHub Windows machine also landed the correct file on a plain drop target, and Esc cancelled a drag.

Known risk: the plugin has an open report of rare Windows drags that never end and freeze the app (https://github.com/crabnebula-dev/drag-rs/issues/94). Recheck it in Tasks 2.5 and 6.4.

The test code is in commit 36d6bd8, in pull request 1.

## 2026-12-24: Task 0.2 passed, tag with `laion/clap-htsat-unfused`

Two CLAP models tagged 87 openly licensed FSD50K sounds from the audio alone, choosing among all 27 taxonomy types. Run on the owner's Windows PC (Intel i5-8400, CPU only):

| Model | Main category | Exact type | Seconds per file |
|---|---|---|---|
| `laion/clap-htsat-unfused` | 78/87 (90%) | 60/87 (69%) | 0.26 |
| `laion/larger_clap_music_and_speech` | 74/87 (85%) | 56/87 (64%) | 0.43 |

The bar for continuing as planned was 80% on main categories. The smaller model wins on both accuracy and speed. At 0.26 seconds each, 10,000 files take about 45 minutes.

| Main category (smaller model) | Main category | Exact type |
|---|---|---|
| Drums | 31/32 | 25/32 |
| Bass | 11/11 | 7/11 |
| Keys | 2/4 | 2/4 |
| Guitar | 3/4 | 3/4 |
| Strings | 4/4 | 4/4 |
| Brass/Wind | 4/4 | 4/4 |
| Vocals | 11/12 | 5/12 |
| FX | 12/16 | 10/16 |

Its worst mistakes were an organ note tagged Brass/Wind (99% sure), a guitar pluck tagged Bass Guitar (78%) and jingling keys tagged Percussion (69%). It never tagged speech as Spoken, and mixed up Synth Bass with 808. Exact types need the filename clues (Task 3.2) and user corrections. A confidence threshold alone will not catch mistakes like the organ.

Limits: there were 3 or 4 sounds per type, so single-type scores are rough. The models were trained partly on Freesound, where FSD50K comes from, so real packs may score lower. Labels came from titles, tags and FSD50K's checked labels, and nobody listened to them. FSD50K had no usable synth leads, pads, plucks, stabs or risers, so 20 generated sounds stood in and were scored separately: both models got 20/20 main categories. Task 3.5 must include real ones.

The test code is in commit 8b082a8, in pull request 2.
