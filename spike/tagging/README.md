# Tagging test (Task 0.2)

Throwaway test. It checks how well two free AI models can tell what a sound is
from the audio alone. They never see file names.

## Run it

1. Download this branch as a zip from the pull request and extract it.
2. Open `spike\tagging` and double-click `run.bat`. If Windows shows a warning,
   choose **More info > Run anyway**.
3. Wait for "Done". The first run downloads about 2 GB, including the test
   sounds. Nothing is uploaded.
4. Send back `report.md` from the same folder.

`run.bat` installs [uv](https://docs.astral.sh/uv/), which fetches Python and
the packages.

## The sounds

`test_sounds.csv` lists every sound with its label, author and license (CC0 or
CC BY). They come from the evaluation half of
[FSD50K](https://zenodo.org/records/4060432). The label comes from the
uploader's title and tags plus FSD50K's own checked labels. Nobody has listened
to them for this test.
