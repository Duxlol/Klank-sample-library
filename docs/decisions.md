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

## 2026-12-24: Tasks go into `dev`, tested versions into `main`

Task pull requests go into `dev`. At the end of each phase, one pull request takes `dev` into `main`, after the owner has tried the app. `main` then always holds a version that works, at the cost of one extra merge per phase.

## 2026-12-24: Plain SQL migrations

Numbered SQL files and a short function that applies them replace a migration library. The app has one SQLite database, so a dependency adds little.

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

## 2026-12-24: How Phase 4 search differs from the plan

- The speed limits are measured with 80,000 sounds instead of 50,000, because the sound collector can fetch that many.
- The numbers beside each filter load in their own request, with a 300 ms limit. The list itself keeps the plan's 100 ms.
- Mood words such as "dusty" sort by closeness to the AI model's idea of the word. They are not yes/no tags, which would hide good sounds whenever the model is wrong.

## 2026-12-24: The app's look is "Afterhours ruler" with the "Shapes" sidebar

The owner chose it from several drawings: https://claude.ai/artifact/HePRvHTuKCyCzT1tVfuycG (pages "Round 2" and "Look E, all screens"). It is dark purple, each main category has one color, and waveforms are drawn to length on a shared time scale. The sounds stay a list instead of tiles, because the right one has to be found quickly.

Keys, Guitar, Strings and Brass/Wind share one color and one sidebar entry, "Instruments". The categories themselves do not change.

The font, Instrument Sans, comes from the npm package `@fontsource-variable/instrument-sans` (SIL Open Font License 1.1), so the app needs no internet for it.

## 2026-12-24: Task 3.5 scored the tags, and the 80% goal is only just met

`just eval` scores the tags on 461 openly licensed sounds from FSD50K and the Freesound Loop Dataset, listed in `backend/eval/sounds.csv`. The limits were chosen on one half. These are the results on the other half, which shares no uploader with it. A tag left empty counts as not right.

| Held-out half | Audio alone | Audio and names |
|---|---|---|
| Main category | 155/193 (80%), 28 wrong, 10 empty | 167/193 (87%), 19 wrong, 7 empty |
| Exact type | 109/157 (69%), 39 wrong, 9 empty | 122/157 (78%), 24 wrong, 11 empty |
| Tempo within 1 BPM | 16/28 (57%), 5 wrong, 7 empty | 24/28 (86%), 4 wrong, 0 empty |
| Key | 4/29 (14%), 3 wrong, 22 empty | 6/29 (21%), 3 wrong, 20 empty |

The goal was 80% on main categories from the held-out sounds. With 193 sounds the true value could be about 6 points higher or lower, and the tuning half got 77%. Some labels were taken from names, so the second column flatters.

| Main category (audio alone) | Precision | Recall |
|---|---|---|
| Bass | 17/19 | 17/23 |
| Brass/Wind | 9/9 | 9/9 |
| Drums | 53/65 | 53/56 |
| FX | 28/30 | 28/40 |
| Guitar | 8/8 | 8/9 |
| Keys | 3/3 | 3/9 |
| Strings | 8/12 | 8/9 |
| Synth | 17/24 | 17/19 |
| Vocals | 12/13 | 12/19 |

Two limits changed. A category now needs 45% confidence instead of 40%, which on the tuning half removed 8 wrong tags and 2 right ones. A loop's rhythm may fit its length a little less exactly, which found 3 more tempos there and no wrong ones. On the held-out half, that gave 2 more right tempos and 2 more wrong ones.

Weak spots: key from audio is mostly left empty, pianos and organs are often missed, and bass guitar is often called an 808. Risers, plucks, stabs, 808s, toms and vocal chops had fewer than 10 sounds each, so their results prove nothing. Nobody listened to the labels.

## 2026-12-24: Phase 7 without Archive.org, Freesound or an importer interface

The sound collector already brings in tens of thousands of sounds with their licenses, and the app imports its folder like any other. An Archive.org importer would need a list of items reviewed by hand, and Freesound's API terms forbid building a similar database. With one importer, a shared interface has no second use.

## 2026-12-24: The app updates itself from GitHub's releases page

The owner wants to update with one click instead of running each new installer. Tauri's own updater does this for free, and the repository is public, so the app can read the releases page without an account. It only sees published, finished versions.

The app only accepts an installer signed with the owner's key, for exactly the version it was offered. The private key is in the GitHub environment `release`, which only works from `main` and with the owner's approval, and the owner keeps a copy. If it is lost, a new key works too, but everyone has to run one more installer by hand.

## 2026-12-25: Tagging analyzes several sounds at once, in threads

The worker analyzes one sound per processor core, up to 6, and each sound uses one core. On the 461 scored sounds (10 seconds on average) and a 4-core GitHub machine, that took 63 seconds instead of 110 to 131 on Windows, and 43 instead of 104 to 106 on Linux. All 461 results stayed the same, so `ANALYSIS_VERSION` did not change and nothing is tagged again.

Separate processes were about 20% faster in a test without the AI model, but each would load its own copy of the model. On Windows they could also keep running after a pause, because ending a process there does not end the ones it started.

## 2026-12-25: More vocals are found, and new tags no longer need the audio

The owner found most vocals untagged. Two causes were likely: the tagging run had not reached them, and the tagger knew few kinds of voices. The list of labeled sounds had only 38 vocals, so 88 more from FSD50K were added. It now has 549 sounds.

Vocals now have several descriptions, such as a choir, a shout or a whisper, and the closest one counts. They need 35% confidence instead of 45%. Names with words such as "adlib", "vocalchop" or "laugh" count as vocals. "Hook", "verse" and "rap" do not, because other sounds in a pack have them too. All of this was chosen on the tuning half. These are the results on the other half:

| Held-out half | Before | After |
|---|---|---|
| Vocals found, audio alone | 38/70 (54%) | 58/70 (83%) |
| Vocals found, audio and names | 42/70 (60%) | 61/70 (87%) |
| Tagged as Vocals and right, audio alone | 38/39 (97%) | 58/61 (95%) |
| Main category, all sounds, audio alone | 181/244 (74%) | 201/244 (82%) |
| Main category, the 193 sounds from Task 3.5 | 155/193 (80%) | 157/193 (81%) |

The goal was to find 85% of the vocals, so the audio alone just misses it. Sounds that are now wrongly called vocals include a church bell and wind chimes. The exact type is still weak, and there are only 6 vocal chops. Nobody listened to the labels.

`ANALYSIS_VERSION` is now 3, so every sound gets new tags. `SAME_AUDIO_VERSION` lets the worker reuse the saved AI result and measurements of version 2. Only sounds that were drums or effects and now are not are read again, because their key was never looked for.

## 2026-12-25: The app is called Klank

The owner chose the name. It means "sound" in Dutch and is easy to say in English. A drum plugin, a bass plugin and an amplifier maker also use it, which the owner knew. The repository becomes `Klank-sample-library`, so that people can find it.

Version 0.1.0 was published as Sample Library. Windows takes a new name for another app, so the installer moves the old shortcuts and removes the old program and list entry. It leaves the library in its folder. Names that only the code sees, such as `SAMPLE_LIBRARY_DATA_DIR` and the identifier `local.samplelibrary.app`, stay.

## 2026-12-25: The logo is the original one in the app's colors

The owner compared it with several new drawings. `frontend/public/logo.svg` is the drawing, and `icons/icon.ico` has the same picture in the sizes that Windows uses. The original icon is kept as `docs/logo/original.ico`.

## 2026-12-25: No rewrite in another language to start faster

The owner asked whether Python makes the start slow. Most of the time went to loading packages that only the tagging needs, and version 0.3.0 stops doing that at the start. On a Linux test machine, Python then needs about half a second before it can answer, which is the most a rewrite could save there.

It would mean building about 3,900 lines again, plus 3,500 lines of tests. The tagging depends most on Python, because of `librosa`, and replacing that could change tags. The other parts could move to Rust one at a time, if measurements on a real PC ever ask for it.

## 2026-12-25: A shared, tagged sound library on GitHub, in version 0.4.0

The owner wants everyone to have a tagged library without the AI model, at no cost. The sounds and their tags are made once with the collector and hosted as release files in a separate GitHub organization. Klank will show the whole library from one list, stream small previews, and download an original only when it is dragged. The plan: https://claude.ai/artifact/Bv5xXioFTei6Uugx14H4De

The collector tags with Klank's own import and analysis, on a library of its own, so the tags are the same as Klank's. Hugging Face, Cloudflare R2 and the Internet Archive were compared. GitHub is the only one whose stated free limits fit 57 GB, but it may slow down or suspend an account with far more traffic than others. The list therefore holds the download addresses, so that the files can move.

## 2026-12-26: How Klank uses the shared library

- **One database.** Klank adds the list to the user's own database, so search, filters and "Find similar" treat both kinds of sounds the same. The user turns it on, on the first screen or in the settings.
- **Originals** are only downloaded when someone starts to drag one. They are saved in `Music\Klank` and never deleted, because a song may use them. Previews take at most 500 MB of the disk.
- **The tagger is optional.** Its packages (118 MB) and model (621 MB) are only downloaded for people who want their own folders tagged by listening. Whoever has the model already keeps it. Everyone's sounds are sorted by their names first.
- **Descriptions without the model.** The model worked out 2,400 common words beforehand, and Klank takes the average of the words in a description. In a test with 549 sounds and 38 descriptions, 8 of the 10 best sounds were also among the model's best 30. It is weaker for some, such as "retro video game sound", where only 3 were. Klank names the words it does not know.
- **Vectors** take one byte per number instead of four, which hardly changes the order of similar sounds.

## 2026-12-26: Loops are matched to the project with Signalsmith Stretch

Dragging a loop gives the project a copy in its tempo and key. The original is only read. `python-stretch` makes the copy. It wraps Signalsmith Stretch, and both have the MIT license, which allows an app that is given away and takes donations. It adds about 0.1 MB to the installer.

- `pedalboard`, `pylibrb` (Rubber Band) and `pytsmod` use the GPL.
- `bungee-python` has no Windows version.
- The stretching in `librosa` sounded much worse in measurements.

On made-up loops with a known right answer, it came close to that answer, and mostly closer than the two tools in `ffmpeg`. It then made 1,974 copies of 141 real loops from the scored sounds, on both Windows and Linux, without a crash or a broken value. At 10% faster or slower, drum loops kept 98% to 99% of their hits, usually without a measurable delay. Other loops kept nearly the same mix of notes. Nobody listened to the copies. These are the weak spots:

- At 25% slower, hits get softer. Drums therefore use shorter pieces, which lose about 2 dB of a hit's punch instead of 6.
- Voices that move 3 semitones or more sound like another person.
- A copy can peak higher than its original, up to 10 dB in the worst case. Copies are saved as 32-bit float, so nothing is cut off, but the volume in the project may have to go down.

That is why drums and sounds with an unsure key keep their pitch, a key never moves more than 6 semitones, and a loop plays at half or double tempo when that is closer. One-shots and sounds longer than 60 seconds are never matched.

Copies go to the folder "Matched by Klank" in the folder for collections. They are never deleted, because saved projects point to them. Imports skip that folder.

## 2026-12-26: Dragged loops carry their tempo

The owner dragged a loop into FL Studio, changed the tempo there, and expected the loop to follow. Klank cannot see that tempo, but FL Studio fits a WAV file to the project when the file says its own tempo. The copies now do, in the `acid` part of the file that many programs read. Its layout has no official description, but the owner's test file with it worked.

So every loop with a known BPM is dragged as a copy, also when no project BPM is set in Klank. The samples then stay the same. A copy at half time carries the BPM of the project, not its own, or FL Studio would double it again.

## 2026-12-26: The most useful sounds first

The list was in order of name, so it opened with whatever started with a number. The owner wants hits, notes and ready-made loops first and random noises last, and chose to let this replace the order by name. Folders keep that order. No AI, dependency or database change was needed. It is in `backend/app/search/usefulness.py`:

- **Good:** a known kind. **Fair:** effects, spoken words, unsure tags, loops without a BPM, nearly silent sounds, and sounds published below 32 kHz, which are dull. **Then** sounds without a kind, and **last** foley and sounds whose source calls them a noise. Being short never counts against a sound.
- **The noise names are those of FSD50K**, which cover most of the free library's noises. A user's own sounds have no such tags, so only their kind counts, and correcting the kind of a sound overrules its source.
- **Kinds take turns**, or the list would open with hundreds of orchestra notes. Fair sounds join in after 100 turns.
- **Notes of one instrument stand together**, from low to high, because the owner likes to scroll through them. They are recognized by names that differ only in notes and numbers. The list of everything shows four at a time.
- **What it knows about each sound stays in memory.** Reading it for every page took about 300 ms with 80,000 sounds. Above 5,000 sounds, new tags therefore move a sound only after 10 seconds.

Nobody listened to the result. It was checked by the names, kinds and sources of the first and last 100 of the 15,533 free sounds.

## 2026-12-26: Spanish, Brazilian Portuguese, German and French

These came next because many producers speak them. They work like Dutch, each with a file of its own in `frontend/src`, and a test checks that every language has every text. Claude translated them, and no native speaker has read them yet.

## 2026-12-26: Klank in Dutch, without a translation package

The English text itself is the key: `t("Every kind")` looks it up in `frontend/src/dutch.ts`, and shows the English when there is no translation. That needs no dependency, and the code still reads as English. A test finds texts without a translation and translations that nothing uses.

- **Another language** needs a file like `dutch.ts` and one line in `language.ts`. The few texts of the menu next to the clock are in `background.rs`.
- **The backend stays English.** The page translates its messages, so the API did not change. A new message only needs a line under `MESSAGES`.
- **Stored values stay English**, such as "Vocals", which is only shown as "Zang". Words that producers use in English stay too, such as kick and loop, and so do keys such as "A minor".
- **Not translated:** the patch notes, the installer, messages from Windows, and descriptions in the search box. The AI and the list of common words only know English, and the Dutch texts say so.

## 2026-12-26: More loops carry their tempo

In 0.5.0, a loop with an unsure BPM ("?") was dragged as the original when no project BPM was set. On the 60 scored loops with a known tempo, listening gave a BPM for 39, and 12 of those were unsure. Half of the unsure ones were right, and the other half were exactly half or double. FL Studio then still keeps the loop on the beat, so unsure BPMs now count.

A sound of at least a second with a BPM in its name also counts as a loop, unless it is a one-shot. Many loops do not have the word "loop" in their name. The other 21 of the 60 got no BPM from listening alone. They land as the original, and the app now says so and asks for their BPM.

## 2026-12-26: The tagger learns from labeled sounds instead of descriptions

The owner asked for a much better tagger. Until now it compared the AI model's vector of a sound with descriptions such as "a snare drum". Now it uses weights learned from 25,122 labeled sounds: mostly FSD50K, which volunteers labeled by listening, and also the Freesound Loop Dataset, the one-shot percussion, TinySOL and EGFxSet. All are CC0, public domain or CC BY. `just train-tagger` makes the weights again. They are 64 KB, and there is no new dependency or model.

The weights start from the old descriptions, so types with few sounds still have those to go by. These are the scores on the test half of `just eval`. Nothing by its uploaders was used for the training.

| Test half | Before | After |
|---|---|---|
| Main category, audio alone | 201/244 (82%) | 224/244 (92%) |
| Exact type, audio alone | 130/190 (68%) | 147/190 (77%) |
| Main category, audio and names | not measured again | 233/244 (95%) |

A trial with a part of FSD50K that shares no uploader with the rest went from 37% to 95% right main categories on 6,804 sounds. Four in five of those are effects and everyday noises, which the old tagger was worst at. The final weights learned from that part too, so they cannot be scored on it.

- **One limit for all categories.** Vocals no longer need a lower one.
- **FSD50K's own labels win for its sounds.** The collector saves each in a folder named after its first label. Among the tags, they cannot be told from the uploader's own words.
- **More names count**, such as "SD" for a snare, accordion, harp, timpani and marimba.
- **`ANALYSIS_VERSION` is now 4**, and saved AI results of version 3 are reused. In a trial with the first 15,533 sounds of the free library, 12% got another category, and under 1% have to be read again to look for a key.
- **Klank reads the free library's list again after an update that changes the tagger.** Otherwise a list with newer tags that an older Klank had already read would never count.

Still weak: 808s, risers, plucks, stabs and toms have fewer than 10 scored sounds each, so nothing is proven about them. Synth basses are often called an 808, a bass guitar or a synth. Tempo and key did not change. The training sounds come from Freesound, like the scored ones, so commercial packs may score lower.

## 2026-12-27: A website on GitHub Pages

The owner wants people, for example from Reddit, to find Klank. The page is plain HTML in `website/`, without a build step or a new dependency, and GitHub Pages hosts it for free. It is published from `main`, so it only changes when `dev` goes into `main`. That does not make a new release, because the version stays the same.

The beat on the page plays sounds that the page makes itself, so it needs no audio files. The font comes from Google Fonts.

## 2026-12-29: New free sounds show up within about an hour

Klank reads the small file of the free library at start and every hour, instead of every 24 hours. The whole list is only downloaded when it changed. The window asks the backend for news every minute, so the list and its numbers need no restart.

The owner chose a small "312 new" label next to "Every kind" over a card and a bar. Large numbers are shortened to "62k new", because the row has no more room, and languages with a longer name for that row show "+62k". The number lives in memory, so quitting Klank forgets it. Remembering it would need a database change.

## 2026-12-29: Plain numbers in names count as BPM

Many packs write `Loop_Am_120` without "bpm". Klank now reads such a number when the name or folder says that the sound is a loop, or the name has a key. It has to be the only number from 60 to 200, and not be part of a word, such as `P101`.

In the 9,493 names of the Freesound Loop Dataset, this read 133 more tempos, and 129 matched the BPM in its data. That flatters, because some of those BPMs come from the same names.

## 2026-12-29: A sound can have just a note

An 808 in F# is neither major nor minor, so it had no key at all. It now shows `F#`. The owner approved one new column for this, `note` in `analysis`.

- **A column of its own**, because `key_root` is only allowed together with `key_mode`. Klank 0.5.5 and older would fail on a list that breaks that rule. They ignore the new column.
- **"Fits my project"** accepts a note that is in the project's key. A lone note never changes the pitch of a loop, because the right move is unknown.
- **Names:** `F#`, `Bb` and `C3` are read. A lone `A` is not, because "Kick A" is a version, and neither is a number in front, as in "B3 Dubstep Loop".

## 2026-12-29: The BPM is the most likely one, not only a perfect one

Klank only gave a loop a BPM when its rhythm filled the file with whole bars. An echo after the last beat was enough to leave it empty. Now it compares every tempo from 60 to 200 on six clues, such as how alike the loop is to itself a beat or a bar later, and whether whole bars fill the file. Tempos near 120 get a head start. The weights of the clues are eight numbers in `rhythm.py`, learned from loops in the Freesound Loop Dataset. No dependency was added.

This is by listening alone, on 767 loops by 285 uploaders. Each was scored with weights that did not learn from its uploader:

| | Before | Now |
|---|---|---|
| Right within 1 BPM | 354 (46%) | 520 (68%) |
| Half or double | 49 (6%) | 52 (7%) |
| Wrong | 39 (5%) | 62 (8%) |
| Empty | 325 (42%) | 133 (17%) |

On the loops of the test half of `just eval`, which nothing was chosen on, 16 of 27 were right before and 24 now. The other 3 are half or double.

- **How sure it has to be:** 40%, or 20% when the name or folder says that the sound is a loop. Below 60% the app shows a "?". Of 152 sounds that are not called loops, 17 reach 40%, and most of those do have a beat. Before, 10 got a BPM.
- **A wrong BPM also goes into FL Studio** with a dragged loop. The Original button gives the loop without it.
- **Beat This**, an AI model for beats, was tried and got fewer right than Klank already did.
- **`ANALYSIS_VERSION` is now 5** and everything is listened to again, because the measurements changed.

## 2026-12-29: Finding the key from the notes in a sound

Klank compared all the pitches in a sound with what is typical for each key, and overtones and drums blurred those. Now a small AI model first hears which notes are played, and the key follows from the notes. The owner approved a free model for this if it was clearly better.

This is by listening alone, on 191 loops that are not drums and have a key from their uploader:

| | Before | Now |
|---|---|---|
| Right key, or the root as a lone note | 52 (27%) | 95 (50%) |
| A fifth off, relative or parallel, which shares most notes | 32 (17%) | 35 (18%) |
| Wrong | 15 (8%) | 24 (13%) |
| Empty | 92 (48%) | 37 (19%) |

On the test half of `just eval`, which nothing was chosen on, 5 of 29 were right before and 15 now, with 3 wrong and 11 empty.

- **The model is Spotify's Basic Pitch** (Apache-2.0), 0.23 MB, kept in `backend/app/analysis` with its license. It runs with the ONNX Runtime that the tagger already has, so there is no new dependency. It takes about half a second per loop.
- **S-KEY**, an AI model made for keys, was right on 54% too, but its weights are for non-commercial research only.
- **Lone notes:** when 70% of what is heard is one pitch, the sound gets just that note, as an 808 does. Of 339 single notes of 113 instruments in VCSL, 290 are recognized as one, and 283 of those are the right note.
- **How sure it has to be:** 30%. Below 50% the app shows a "?". Of the 67 loops above that, 54 are right.
- **Noise stays empty:** a sound needs a note for at least a tenth of its length.
- Half of the keys being right is less than the three in four we hoped for. A key in the name still counts first.

## 2026-12-29: Loops use the BPM and key of their pack

A loop without a BPM or key in its own names now gets the one that the names of the other sounds in its folder agree on. That counts more than listening. The owner approved this, and measuring showed that it helps the loops that Klank is sure of too.

Of the Freesound loops with a trusted BPM, 573 are in a pack whose other names agree:

| | By listening | From the pack |
|---|---|---|
| Right within 1 BPM | 403 (70%) | 556 (97%) |

For keys only 22 loops could be checked, and the pack was right for all of them.

- **What counts as agreeing:** at least 4 names give a BPM, 80% of those give the same one, and those are at least half of the sounds in the folder. The last rule was not measured. It keeps a few names from deciding for a large folder of mixed sounds.
- **Only loops.** A single hit in a pack often has another key and has no BPM.
- **Only the same folder,** because many people keep all their packs in one place.

## 2026-12-29: A second opinion on keys from Drone

The key test was small, so Klank was tested again on 534 loops of the Freesound Loop Dataset with a trusted key: two music experts chose the same one, or the uploader wrote it in the name. The owner approved the test and adding the best free key model. By listening alone:

| | Before | Now |
|---|---|---|
| Right key, or the root as a lone note | 308 (58%) | 352 (66%) |
| A fifth off, relative or parallel, which shares most notes | 71 (13%) | 72 (13%) |
| Wrong | 48 (9%) | 50 (9%) |
| Empty | 107 (20%) | 60 (11%) |

- **The model is [Drone](https://huggingface.co/lvndry/drone)** (MIT), 0.46 MB, downloaded with the tagger. It judges the whole sound, and Klank weighs that against how well the notes from Basic Pitch fit each key. Together they beat either one alone. Short loops are repeated to 20 seconds first, because Drone learned from whole songs. There is no new dependency.
- **What Drone learned from:** its author used key labels from FMAKv2 (CC BY), GiantSteps+ (CC BY-SA) and GiantSteps MTG Key, which states no license. The labels are not in the model or in Klank.
- **keysh** was left out, because its weights are for non-commercial use only. More clues, such as the bass and the last chord, did not help.
- **How sure it has to be** stays 30%, with a "?" below 50%. Of the 313 keys above that, not counting lone notes, 259 are right.
- **100% is out of reach.** When two experts both gave a loop a key, they chose the same one for only 299 of 548 loops.

## 2026-12-29: Sounds called a loop get a BPM that producers choose

Klank learned tempos from about 800 loops. Now it learned from about 1,900 of the Freesound Loop Dataset, whose BPM two experts, or an expert and the uploader, agree on. The owner approved this. The table has the 1,972 loops that are called a loop. By listening alone, each scored with weights that did not learn from its uploader:

| | Before | Now |
|---|---|---|
| Right within 1 BPM | 1,494 (76%) | 1,556 (79%) |
| Half, double or one and a half times | 196 (10%) | 194 (10%) |
| Wrong | 129 (7%) | 134 (7%) |
| Empty | 153 (8%) | 88 (4%) |

- **Two new clues:** a file that whole beats at exactly 140 BPM fill was probably made at 140, and producers like round tempos, such as 120 or 150.
- **Only for sounds called a loop,** by their name, folder or tags. Other sounds, such as voices and noises, more often got a BPM they do not have.
- **About 80% is the limit** of these measurements. Thirteen sets of clues and a small neural network all ended there.
