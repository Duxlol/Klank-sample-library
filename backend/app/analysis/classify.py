"""Chooses a category by comparing a sound with a description of each one."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from app.analysis.taxonomy import DESCRIPTIONS, Label

Vectors = np.ndarray[tuple[int, ...], np.dtype[np.float32]]
# The likelihood of every type, grouped by category
Shares = dict[str, dict[str | None, float]]

PHRASINGS = ("{}", "the sound of {}", "a music production sample of {}")
# How strongly the model separates close matches. This value was learned in its training.
SHARPNESS = 18.66
# Below these, a guess is wrong too often to store. Chosen with `just eval`.
MIN_CATEGORY_CONFIDENCE = 0.45
# The model is less sure about voices, and still right most of the time.
MIN_VOCALS_CONFIDENCE = 0.35
MIN_TYPE_CONFIDENCE = 0.4


@dataclass(frozen=True)
class Guess:
    """Without a category, the confidence is that of the best guess that was rejected."""

    category: str | None
    sub_category: str | None
    confidence: float


class Classifier:
    def __init__(self, embed_texts: Callable[[Sequence[str]], Vectors]) -> None:
        self._labels: list[Label] = list(DESCRIPTIONS)
        descriptions = [text for texts in DESCRIPTIONS.values() for text in texts]
        phrases = [phrase.format(text) for text in descriptions for phrase in PHRASINGS]
        vectors = embed_texts(phrases).reshape(len(descriptions), len(PHRASINGS), -1).mean(axis=1)
        self._vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        counts = [len(texts) for texts in DESCRIPTIONS.values()]
        # Where each type's descriptions start.
        self._starts = np.cumsum([0, *counts[:-1]])

    def classify(self, sound: Vectors) -> Guess:
        return choose(self.shares(sound))

    def shares(self, sound: Vectors) -> Shares:
        """How likely each type is, compared with all the others."""
        closeness = SHARPNESS * np.maximum.reduceat(self._vectors @ sound, self._starts)
        shares = np.exp(closeness - closeness.max())
        shares /= shares.sum()
        by_category: Shares = {}
        for (category, sub_category), share in zip(self._labels, shares, strict=True):
            by_category.setdefault(category, {})[sub_category] = float(share)
        return by_category


def choose(
    shares: Shares,
    min_category_confidence: float = MIN_CATEGORY_CONFIDENCE,
    min_type_confidence: float = MIN_TYPE_CONFIDENCE,
) -> Guess:
    """Choose the main category first, then the exact type within it."""
    category = max(shares, key=lambda name: sum(shares[name].values()))
    types = shares[category]
    confidence = sum(types.values())
    if category == "Vocals":
        min_category_confidence = min(min_category_confidence, MIN_VOCALS_CONFIDENCE)
    if confidence < min_category_confidence:
        return Guess(None, None, confidence)
    best_type = max(types, key=lambda name: types[name])
    is_clear = types[best_type] / confidence >= min_type_confidence
    return Guess(category, best_type if is_clear else None, confidence)
