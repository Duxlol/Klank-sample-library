"""Reads the labels that people gave to the sounds of FSD50K, a large set of Freesound sounds.

Volunteers checked these by listening, so they beat the names and the AI model.
"""

from collections.abc import Iterable
from pathlib import Path

from app.analysis.taxonomy import Label

# Every sound also has the wider labels, such as "Drum" and "Percussion" for a snare drum.
# Labels that fit several categories, such as "Music" or "Scratching", are left out on purpose.
CHECKED_LABELS: dict[Label, tuple[str, ...]] = {
    ("Drums", None): ("Percussion", "Drum", "Drum kit"),
    ("Drums", "Kick"): ("Bass drum",),
    ("Drums", "Snare"): ("Snare drum",),
    ("Drums", "Clap"): ("Clapping",),
    ("Drums", "Hi-Hat"): ("Hi-hat",),
    ("Drums", "Cymbal"): ("Cymbal", "Crash cymbal"),
    ("Drums", "Percussion"): (
        "Tabla",
        "Cowbell",
        "Tambourine",
        "Rattle (instrument)",
        "Gong",
        "Mallet percussion",
        "Glockenspiel",
        "Marimba and xylophone",
        "Finger snapping",
    ),
    ("Bass", "Bass Guitar"): ("Bass guitar",),
    ("Guitar", None): ("Guitar", "Acoustic guitar", "Electric guitar", "Strum"),
    ("Keys", None): ("Keyboard (musical)", "Piano", "Organ", "Accordion"),
    ("Strings", None): ("Bowed string instrument", "Harp"),
    ("Brass/Wind", None): (
        "Brass instrument",
        "Trumpet",
        "Wind instrument and woodwind instrument",
        "Harmonica",
    ),
    ("Vocals", None): ("Human voice", "Crying and sobbing", "Sigh"),
    ("Vocals", "Phrase"): ("Singing", "Female singing", "Male singing"),
    ("Vocals", "Chop"): (
        "Laughter",
        "Giggle",
        "Chuckle and chortle",
        "Screaming",
        "Shout",
        "Yell",
    ),
    ("Vocals", "Spoken"): (
        "Speech",
        "Female speech and woman speaking",
        "Male speech and man speaking",
        "Child speech and kid speaking",
        "Conversation",
        "Speech synthesizer",
        "Whispering",
    ),
    ("FX", None): (
        "Aircraft",
        "Alarm",
        "Animal",
        "Buzz",
        "Engine",
        "Respiratory sounds",
        "Burping and eructation",
        "Fart",
        "Telephone",
        "Rail transport",
        "Vehicle",
        "Thump and thud",
    ),
    ("FX", "Impact"): ("Explosion", "Boom", "Gunshot and gunfire", "Fireworks"),
    ("FX", "Sweep"): ("Whoosh and swoosh and swish",),
    ("FX", "Texture"): (
        "Rain",
        "Thunder",
        "Thunderstorm",
        "Wind",
        "Fire",
        "Ocean",
        "Stream",
        "Waves and surf",
        "Crackle",
        "Hiss",
        "Applause",
        "Crowd",
        "Cheering",
        "Chatter",
        "Wind chime",
        "Church bell",
    ),
    ("FX", "Foley"): (
        "Domestic sounds and home sounds",
        "Door",
        "Walk and footsteps",
        "Run",
        "Writing",
        "Typing",
        "Zipper (clothing)",
        "Coin (dropping)",
        "Keys jangling",
        "Crumpling and crinkling",
        "Tearing",
        "Tools",
        "Camera",
        "Clock",
        "Mechanisms",
        "Knock",
        "Glass",
        "Squeak",
        "Wood",
    ),
}
MEANINGS = {name: label for label, names in CHECKED_LABELS.items() for name in names}


def read_checked_folder(path: Path) -> Label | None:
    """The collector puts these sounds in folders such as "FSD50K/Snare drum", by their first label.

    Their other labels end up among the tags, where nothing tells them from the uploader's own.
    """
    return MEANINGS.get(path.parent.name) if path.parent.parent.name == "FSD50K" else None


def agree_on(labels: Iterable[str]) -> Label | None:
    """The one thing that all the labels of a sound say."""
    meanings = {MEANINGS[label] for label in labels if label in MEANINGS}
    if ("Bass", "Bass Guitar") in meanings:
        meanings.discard(("Guitar", None))  # the wider label of every bass guitar
    categories = {category for category, _ in meanings}
    if len(categories) != 1:
        return None
    types = {sub_category for _, sub_category in meanings if sub_category}
    return categories.pop(), types.pop() if len(types) == 1 else None
