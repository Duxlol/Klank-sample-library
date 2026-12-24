"""Score two CLAP models on labeled sounds and write report.md."""

import csv
import os
import platform
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile
import soxr
import torch
from huggingface_hub import hf_hub_download
from transformers import AutoProcessor, ClapModel

from generate import generate_sounds
from prompts import DESCRIPTIONS, PHRASINGS

HERE = Path(__file__).parent
LABELS = list(DESCRIPTIONS)
SAMPLE_RATE = 48_000
# CLAP listens to 10 seconds and picks a random window from anything longer,
# so cut the clip here to get the same answer on every run.
MAX_SAMPLES = 10 * SAMPLE_RATE

SOUNDS_REPO = "Fhrozen/FSD50k"
SOUNDS_REVISION = "ccf1acaff12f3f4a4c10052dddafbb6d22152c9b"
MODELS = {
    "laion/clap-htsat-unfused": "8fa0f1c6d0433df6e97c127f64b2a1d6c0dcda8a",
    "laion/larger_clap_music_and_speech": "195c3a3e68faebb3e2088b9a79e79b43ddbda76b",
}

Label = tuple[str, str]


@dataclass
class Sound:
    path: Path
    title: str
    label: Label
    generated: bool = False


@dataclass
class Guess:
    sound: Sound
    label: Label
    confidence: float
    seconds: float


def download_sounds() -> list[Sound]:
    with (HERE / "test_sounds.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    sounds = []
    for number, row in enumerate(rows, start=1):
        print(f"\rDownloading sounds: {number}/{len(rows)}", end="", flush=True)
        path = hf_hub_download(
            SOUNDS_REPO,
            f"clips/{row['split']}/{row['clip_id']}.wav",
            repo_type="dataset",
            revision=SOUNDS_REVISION,
        )
        sounds.append(Sound(Path(path), row["title"], (row["category"], row["sub_category"])))
    print()
    return sounds


def load_audio(path: Path) -> np.ndarray:
    audio, rate = soundfile.read(path, dtype="float32", always_2d=True)
    return soxr.resample(audio.mean(axis=1), rate, SAMPLE_RATE)[:MAX_SAMPLES]


def normalize(vectors: torch.Tensor) -> torch.Tensor:
    return vectors / vectors.norm(dim=-1, keepdim=True)


def embed_labels(model: ClapModel, processor) -> torch.Tensor:
    """Return one vector per label, averaged over the phrasings."""
    texts = [phrase.format(text) for text in DESCRIPTIONS.values() for phrase in PHRASINGS]
    inputs = processor(text=texts, return_tensors="pt", padding=True)
    vectors = normalize(model.get_text_features(**inputs).pooler_output)
    return normalize(vectors.reshape(len(LABELS), len(PHRASINGS), -1).mean(dim=1))


def guess_label(model: ClapModel, processor, label_vectors: torch.Tensor, sound: Sound) -> Guess:
    start = time.perf_counter()
    inputs = processor(audio=load_audio(sound.path), sampling_rate=SAMPLE_RATE, return_tensors="pt")
    audio_vector = normalize(model.get_audio_features(**inputs).pooler_output)
    scores = (model.logit_scale_a.exp() * audio_vector @ label_vectors.T).softmax(dim=-1)[0]
    best = int(scores.argmax())
    return Guess(sound, LABELS[best], float(scores[best]), time.perf_counter() - start)


@torch.inference_mode()
def run_model(name: str, revision: str, sounds: list[Sound]) -> list[Guess]:
    print(f"Loading {name}")
    processor = AutoProcessor.from_pretrained(name, revision=revision)
    model = ClapModel.from_pretrained(name, revision=revision).eval()
    label_vectors = embed_labels(model, processor)
    guess_label(model, processor, label_vectors, sounds[0])  # the first call is always slow
    guesses = []
    for number, sound in enumerate(sounds, start=1):
        print(f"\rTagging sounds: {number}/{len(sounds)}", end="", flush=True)
        guesses.append(guess_label(model, processor, label_vectors, sound))
    print()
    return guesses


def group(guesses: list[Guess], part: int) -> dict[str, list[Guess]]:
    """Group guesses by their true main category (part 0) or type (part 1)."""
    groups: dict[str, list[Guess]] = {}
    for guess in guesses:
        groups.setdefault(guess.sound.label[part], []).append(guess)
    return groups


def score_table(heading: str, groups: dict[str, list[Guess]]) -> list[str]:
    lines = [f"| {heading} | Main category right | Exact type right |", "|---|---|---|"]
    for name, guesses in groups.items():
        total = len(guesses)
        main = sum(g.label[0] == g.sound.label[0] for g in guesses)
        exact = sum(g.label == g.sound.label for g in guesses)
        main_score = f"{main}/{total} ({main / total:.0%})"
        exact_score = f"{exact}/{total} ({exact / total:.0%})"
        lines.append(f"| {name} | {main_score} | {exact_score} |")
    return [*lines, ""]


def report_model(name: str, guesses: list[Guess]) -> list[str]:
    real = [g for g in guesses if not g.sound.generated]
    generated = [g for g in guesses if g.sound.generated]
    seconds = [g.seconds for g in guesses]
    wrong = [g for g in guesses if g.label[0] != g.sound.label[0]]
    wrong.sort(key=lambda g: g.confidence, reverse=True)
    mixups = Counter((g.sound.label[1], g.label[1]) for g in guesses if g.label != g.sound.label)
    return [
        f"## {name}",
        "",
        f"Seconds per file: {np.mean(seconds):.2f} average, {max(seconds):.2f} slowest",
        "",
        *score_table("Overall", {"Real sounds": real, "Generated sounds": generated}),
        *score_table("Category (real sounds)", group(real, 0)),
        *score_table("Type (real sounds)", group(real, 1)),
        *score_table("Type (generated sounds)", group(generated, 1)),
        "Worst mistakes (wrong main category, most confident first):",
        "",
        *(
            f"- {g.sound.title}: {' / '.join(g.sound.label)} tagged as "
            f"{' / '.join(g.label)} ({g.confidence:.0%} sure)"
            for g in wrong[:10]
        ),
        "",
        "Most common mix-ups:",
        "",
        *(f"- {right} tagged as {got}: {count}" for (right, got), count in mixups.most_common(10)),
        "",
    ]


def main() -> None:
    print("Making synth sounds")
    made = generate_sounds(HERE / "generated")
    sounds = download_sounds()
    sounds += [Sound(path, path.stem, label, generated=True) for path, label in made]
    lines = [
        "# Tagging test",
        "",
        f"- Sounds: {len(sounds) - len(made)} real, {len(made)} generated",
        f"- Processor: {platform.processor()}, {os.cpu_count()} threads",
        "",
    ]
    for name, revision in MODELS.items():
        lines += report_model(name, run_model(name, revision, sounds))
    report = "\n".join(lines)
    (HERE / "report.md").write_text(report, encoding="utf-8")
    print(report.encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
