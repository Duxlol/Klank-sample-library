# Sound sources

Terms checked on 2026-12-24. The owner approved these sources for the one-time collector in
`tools/collect_sounds`. Only CC0, public domain and CC BY sounds are kept.

| Source | License | Where each sound's license comes from |
|---|---|---|
| [FSD50K](https://zenodo.org/records/4060432) | Differs per sound | `dev_clips_info_FSD50K.json` and `eval_clips_info_FSD50K.json` |
| [Freesound Loop Dataset](https://zenodo.org/records/3967852) | Differs per sound | `metadata.json` in the archive |
| [Freesound One-Shot Percussive Sounds](https://zenodo.org/records/3665275) | Differs per sound | `licenses.txt` |
| [EGFxSet](https://zenodo.org/records/7044411) | CC BY 4.0 | The Zenodo record |
| [TinySOL](https://zenodo.org/records/3685367) | CC BY 4.0 | The Zenodo record |
| [VCSL](https://github.com/sgossner/VCSL) | CC0 1.0 | `LICENSE` in the repository |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | CC0 1.0 | `LICENSE` in the repository |
| [Producer Space](https://archive.org/details/producer-space-cc0-sample-library) | CC0 1.0 | The [license page](https://producerspace.com/license) and the Internet Archive page |
| [Signature Sounds](https://signaturesounds.org) | CC0 1.0 | The page of each pack, linked in `tools/collect_sounds/music_packs.py` |

The last two were checked and approved on 2026-12-29.

## Notes

- **Freesound:** its [API terms](https://freesound.org/help/tos_api) forbid scraping and building a
  similar database, so the collector never contacts Freesound. The first three sources are research
  collections published on Zenodo. Each sound's original license still applies.
- **Limits:** the files are ordinary public downloads that need no account or key. The collector
  downloads one file at a time and waits longer after each failure.
- **Percussion quality:** the one-shot percussion set was published at 16 kHz, so it sounds duller.
  Where a sound is also in FSD50K or the loop set, that copy is kept instead.
- **Changes over time:** Zenodo files are checked against their published checksums, and the GitHub
  sources are fixed to one commit, so every run gets the same sounds.
- **Small set:** about 5 GB for trying out the app, taken from the Zenodo sources only. It reads parts
  of the larger archives over the web instead of downloading them whole.
- **Producer Space:** only the vocals and vocal effects, not the packs of spoken words. The collector
  stops if the Internet Archive page no longer says CC0.
- **Signature Sounds:** its site has no rule about automatic downloads, so the owner downloads the zips.
  Only 19 checked packs are accepted. Spanish Guitar Loops (partly "CC0 found files"), choir packs
  that do not name their singers, and Casio SA-1 (no license on its page) are left out.

## Left out

- **NSynth** (CC BY 4.0): 305,979 notes at 16 kHz would swamp the library and slow down search.
- **Expanded Groove MIDI Dataset** (CC BY 4.0): 90 GB of full drum performances, not samples.
- **Drum and Percussion Kits** (Zenodo 3994999): mostly taken from SampleSwap, so the original
  licenses are unclear.
