"""Teaches the tagger from thousands of labeled sounds: `just train-tagger`.

The AI model turns each sound into a vector. This learns which vectors belong to which category and
type, and saves the result as `app/analysis/tagger_weights.npy`. Descriptions in words are where it
starts from, so a type with few labeled sounds still has something to go by. For some of those types
it also learns from sounds that `made_sounds.py` makes.

Everything by the people behind the test half of `just eval` is left out, so that its score is about
sounds the tagger has never heard. The first run downloads and listens to about 25,000 sounds, which
takes hours. It continues where it stopped, and later runs take a few minutes.
"""

import logging
from collections import Counter
from collections.abc import Callable, Sequence

import numpy as np

from app.analysis.audio import load_audio
from app.analysis.classify import WEIGHTS, Vectors
from app.analysis.model_files import CLAP_FILES, download_model
from app.analysis.taxonomy import TAXONOMY, Label
from app.settings import data_dir, model_dir
from tools.labeled_sounds import fetch_sounds, read_list
from tools.made_sounds import made_sounds
from tools.training_sounds import collect_vectors

# What each type sounds like, in words the AI model can compare with audio. Several descriptions
# cover a type with very different sounds, and the closest one counts.
DESCRIPTIONS: dict[Label, tuple[str, ...]] = {
    ("Drums", "Kick"): ("a kick drum",),
    ("Drums", "Snare"): ("a snare drum",),
    ("Drums", "Clap"): ("a hand clap",),
    ("Drums", "Hi-Hat"): ("a hi-hat",),
    ("Drums", "Cymbal"): ("a crash or ride cymbal",),
    ("Drums", "Tom"): ("a tom drum",),
    ("Drums", "Percussion"): ("hand percussion such as a shaker, tambourine, cowbell or bongo",),
    ("Drums", "Full Loop"): ("a full drum beat loop",),
    ("Bass", "808/Sub"): ("a deep 808 sub bass",),
    ("Bass", "Synth Bass"): ("a synth bass",),
    ("Bass", "Bass Guitar"): ("a bass guitar",),
    ("Synth", "Lead"): ("a synth lead melody",),
    ("Synth", "Pad"): ("a soft sustained synth pad",),
    ("Synth", "Pluck"): ("a short synth pluck",),
    ("Synth", "Stab/Chord"): ("a synth chord stab",),
    ("Keys", None): ("a piano, electric piano or organ",),
    ("Guitar", None): ("a guitar",),
    ("Strings", None): ("bowed strings such as a violin or cello",),
    ("Brass/Wind", None): ("a brass or woodwind instrument",),
    ("Vocals", "Phrase"): (
        "a person singing a phrase",
        "a choir singing",
        "a singing voice",
        "an acapella vocal",
        "processed vocals with effects",
    ),
    ("Vocals", "Chop"): (
        "a short vocal chop",
        "a person shouting a word",
        "a person laughing or screaming",
    ),
    ("Vocals", "Spoken"): (
        "a person speaking",
        "a person whispering",
        "a voice saying a word",
    ),
    ("FX", "Riser"): ("a rising tension riser sound effect",),
    ("FX", "Impact"): ("a cinematic impact or explosion",),
    ("FX", "Sweep"): ("a whoosh or sweep sound effect",),
    ("FX", "Texture"): ("a background noise texture or drone",),
    ("FX", "Foley"): ("foley of everyday objects, doors or footsteps",),
}
PHRASINGS = ("{}", "the sound of {}", "a music production sample of {}")
# How strongly the model separates close matches. This value was learned in its training.
SHARPNESS = 18.66

# How freely the weights may move away from the descriptions. Chosen on the tuning half.
FREEDOM_OF_CATEGORIES = 5.0
FREEDOM_OF_TYPES = 0.3
STEPS = 1200
# The tuning half has rare types that were picked with care, so its sounds count more than once.
REPEATS = 3


def main() -> None:
    # The rest of this file has to work without the optional model packages.
    from app.analysis.clap import ClapAudioModel, ClapTextModel

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    download_model(model_dir(), CLAP_FILES, lambda done, total: None)
    model = ClapAudioModel(model_dir(), threads=1)
    scored = read_list()
    test = [sound for sound in scored if sound.split == "test"]
    vectors, labels = collect_vectors(
        data_dir() / "training-sounds",
        lambda path: model.embed_audio(load_audio(path)),
        left_out_authors={sound.author for sound in test},
        left_out_files={sound.file for sound in scored},
    )

    folder = data_dir() / "labeled-sounds"
    tuning = [sound for sound in scored if sound.split == "tune" and sound.category]
    fetch_sounds(tuning, folder)
    for sound in tuning:
        vector = model.embed_audio(load_audio(sound.path_in(folder)))
        vectors += [vector] * REPEATS
        labels += [(sound.category or "", sound.sub_category)] * REPEATS

    for label, audio in made_sounds():
        vectors.append(model.embed_audio(audio))
        labels.append(label)

    logging.info("Learning from %d sounds", len(labels))
    descriptions = describe(ClapTextModel(model_dir()).embed_texts)
    np.save(WEIGHTS, train(np.array(vectors), labels, descriptions))
    logging.info("Saved %s", WEIGHTS)


def describe(embed_texts: Callable[[Sequence[str]], Vectors]) -> dict[Label, Vectors]:
    """What the model makes of each type's descriptions."""
    described = {}
    for label, texts in DESCRIPTIONS.items():
        vectors = [
            embed_texts([phrase.format(text) for phrase in PHRASINGS]).mean(axis=0)
            for text in texts
        ]
        described[label] = np.mean([v / np.linalg.norm(v) for v in vectors], axis=0)
    return described


def train(vectors: Vectors, labels: list[Label], descriptions: dict[Label, Vectors]) -> Vectors:
    """One row for each category and then for each type, in the order that Classifier reads."""
    names = [category for category, _ in labels]
    starts = [
        np.mean([vector for (c, _), vector in descriptions.items() if c == category], axis=0)
        for category in TAXONOMY
    ]
    rows = [_fit(vectors, names, list(TAXONOMY), np.array(starts), FREEDOM_OF_CATEGORIES)]
    for category, types in TAXONOMY.items():
        if types:
            known = [i for i, (name, sub) in enumerate(labels) if name == category and sub]
            subs = [labels[i][1] or "" for i in known]
            start = np.array([descriptions[category, name] for name in types])
            rows.append(_fit(vectors[known], subs, types, start, FREEDOM_OF_TYPES))
    return np.concatenate(rows)


def _fit(
    vectors: Vectors, answers: list[str], names: Sequence[str], start: Vectors, freedom: float
) -> Vectors:
    """Multinomial logistic regression that stays close to where it starts."""
    counts = Counter(answers)
    # Rare kinds count more, but not so much that a few odd sounds decide everything.
    importance = np.array([counts[answer] ** -0.5 for answer in answers], dtype=np.float32)
    importance /= importance.sum()
    truth = np.eye(len(names), dtype=np.float32)[[names.index(answer) for answer in answers]]
    # The last column is for the starting value of each row.
    inputs = np.pad(vectors, ((0, 0), (0, 1)), constant_values=1).astype(np.float32)
    first = np.pad(SHARPNESS * (start - start.mean(axis=0)), ((0, 0), (0, 1))).astype(np.float32)
    restraint = np.full(inputs.shape[1], 1 / (freedom * len(vectors)), dtype=np.float32)
    restraint[-1] = 0

    weights = ahead = first
    for step in range(STEPS):
        scores = inputs @ ahead.T
        shares = np.exp(scores - scores.max(axis=1, keepdims=True))
        shares /= shares.sum(axis=1, keepdims=True)
        slope = ((shares - truth) * importance[:, None]).T @ inputs + restraint * (ahead - first)
        # Vectors of length 1 keep the slope from changing faster than this full step allows.
        following = ahead - slope
        ahead = following + step / (step + 3) * (following - weights)
        weights = following
    result: Vectors = weights.astype(np.float32)
    return result


if __name__ == "__main__":
    main()
