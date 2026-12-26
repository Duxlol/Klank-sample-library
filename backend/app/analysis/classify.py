"""Chooses a category from what the AI model heard, with weights learned from labeled sounds."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.analysis.taxonomy import TAXONOMY

Vectors = np.ndarray[tuple[int, ...], np.dtype[np.float32]]
# The likelihood of every type, grouped by category
Shares = dict[str, dict[str | None, float]]

# Made by `just train-tagger`. One row for each category, then one for each type in the order of
# TAXONOMY. Each row has a number for every part of a sound's vector, and then its starting value.
WEIGHTS = Path(__file__).with_name("tagger_weights.npy")
# Below these, a guess is wrong too often to store. Chosen with `just eval`.
MIN_CATEGORY_CONFIDENCE = 0.45
MIN_TYPE_CONFIDENCE = 0.4


@dataclass(frozen=True)
class Guess:
    """Without a category, the confidence is that of the best guess that was rejected."""

    category: str | None
    sub_category: str | None
    confidence: float


class Classifier:
    def __init__(self, weights: Vectors) -> None:
        rows = len(TAXONOMY) + sum(len(types) for types in TAXONOMY.values())
        if len(weights) != rows:
            raise ValueError("The tagger's weights do not belong to these categories.")
        self._weights = weights

    def classify(self, sound: Vectors) -> Guess:
        return choose(self.shares(sound))

    def shares(self, sound: Vectors) -> Shares:
        """How likely each type is: first the category, then the type within it."""
        scores = self._weights[:, :-1] @ sound + self._weights[:, -1]
        by_category: Shares = {}
        start = len(TAXONOMY)
        likely = _softmax(scores[:start])
        for (category, types), share in zip(TAXONOMY.items(), likely, strict=True):
            of_types = _softmax(scores[start : start + len(types)]) if types else np.ones(1)
            by_category[category] = {
                name: float(share * part)
                for name, part in zip(types or (None,), of_types, strict=True)
            }
            start += len(types)
        return by_category


def _softmax(scores: Vectors) -> Vectors:
    powers = np.exp(scores - scores.max())
    shares: Vectors = powers / powers.sum()
    return shares


def choose(
    shares: Shares,
    min_category_confidence: float = MIN_CATEGORY_CONFIDENCE,
    min_type_confidence: float = MIN_TYPE_CONFIDENCE,
) -> Guess:
    """Choose the main category first, then the exact type within it."""
    category = max(shares, key=lambda name: sum(shares[name].values()))
    types = shares[category]
    confidence = sum(types.values())
    if confidence < min_category_confidence:
        return Guess(None, None, confidence)
    best_type = max(types, key=lambda name: types[name])
    is_clear = types[best_type] / confidence >= min_type_confidence
    return Guess(category, best_type if is_clear else None, confidence)
