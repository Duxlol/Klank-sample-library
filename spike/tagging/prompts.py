"""What each category sounds like, in words CLAP can match against audio."""

PHRASINGS = ["{}", "the sound of {}", "a music production sample of {}"]

DESCRIPTIONS = {
    ("Drums", "Kick"): "a kick drum",
    ("Drums", "Snare"): "a snare drum",
    ("Drums", "Clap"): "a hand clap",
    ("Drums", "Hi-Hat"): "a hi-hat",
    ("Drums", "Cymbal"): "a crash or ride cymbal",
    ("Drums", "Tom"): "a tom drum",
    (
        "Drums",
        "Percussion",
    ): "hand percussion such as a shaker, tambourine, cowbell or bongo",
    ("Drums", "Full Loop"): "a full drum beat loop",
    ("Bass", "808-Sub"): "a deep 808 sub bass",
    ("Bass", "Synth Bass"): "a synth bass",
    ("Bass", "Bass Guitar"): "a bass guitar",
    ("Synth", "Lead"): "a synth lead melody",
    ("Synth", "Pad"): "a soft sustained synth pad",
    ("Synth", "Pluck"): "a short synth pluck",
    ("Synth", "Stab-Chord"): "a synth chord stab",
    ("Keys", "Keys"): "a piano, electric piano or organ",
    ("Guitar", "Guitar"): "a guitar",
    ("Strings", "Strings"): "bowed strings such as a violin or cello",
    ("Brass-Wind", "Brass-Wind"): "a brass or woodwind instrument",
    ("Vocals", "Phrase"): "a person singing a phrase",
    ("Vocals", "Chop"): "a short vocal chop",
    ("Vocals", "Spoken"): "a person speaking",
    ("FX", "Riser"): "a rising tension riser sound effect",
    ("FX", "Impact"): "a cinematic impact or explosion",
    ("FX", "Sweep"): "a whoosh or sweep sound effect",
    ("FX", "Texture"): "a background noise texture or drone",
    ("FX", "Foley"): "foley of everyday objects, doors or footsteps",
}
