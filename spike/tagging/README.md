# Tagging test (Task 0.2)

Throwaway test. It checks how well two free AI models can tell what a sound is
from the audio alone. They never see file names.

## Run it

1. Extract the zip somewhere with a short path, such as `Downloads`.
2. Double-click `run.bat`. If Windows shows a warning, choose
   **More info > Run anyway**.
3. Wait for "Done". The first run downloads about 2 GB. Nothing is uploaded.
4. Send back `report.md` from the same folder.
5. Delete the folder. Everything the test downloaded is inside it.

## The sounds

- `test_sounds.csv` lists 87 real sounds with their label, author and license
  (CC0 or CC BY), from [FSD50K](https://zenodo.org/records/4060432). Labels come
  from the uploader's title and tags plus FSD50K's own checked labels. Nobody
  has listened to them for this test.
- Rows marked `dev` (3 toms and 2 808s) come from the half of FSD50K meant for
  training models, so these models may have heard them before.
- FSD50K has no usable synth leads, pads, plucks, stabs or risers.
  `generate.py` makes 20 of those instead. They are scored separately, because
  simple generated sounds are a weaker test than real ones.
