"""The categories a sound can have, and the words in names that point to each one."""

TAXONOMY: dict[str, tuple[str, ...]] = {
    "Drums": ("Kick", "Snare", "Clap", "Hi-Hat", "Cymbal", "Tom", "Percussion", "Full Loop"),
    "Bass": ("808/Sub", "Synth Bass", "Bass Guitar"),
    "Synth": ("Lead", "Pad", "Pluck", "Stab/Chord"),
    "Keys": (),
    "Guitar": (),
    "Strings": (),
    "Brass/Wind": (),
    "Vocals": ("Phrase", "Chop", "Spoken"),
    "FX": ("Riser", "Impact", "Sweep", "Texture", "Foley"),
}

Label = tuple[str, str | None]

# Phrases are comma-separated and lowercase. Longer ones win, so "bass drum" is not a bass.
# Plurals match by themselves.
CLEAR_WORDS: dict[Label, str] = {
    ("Drums", None): "drum, drum kit, percussion one shot",
    ("Drums", "Kick"): "kick, kick drum, bass drum, bd",
    ("Drums", "Snare"): "snare, snare drum, snr",
    ("Drums", "Clap"): "clap, handclap, hand clap",
    ("Drums", "Hi-Hat"): "hat, hihat, hi hat, hh",
    ("Drums", "Cymbal"): "cymbal, crash cymbal, ride cymbal",
    ("Drums", "Tom"): "tom, tom tom, floor tom",
    ("Drums", "Percussion"): (
        "perc, percussion, shaker, tambourine, bongo, conga, cowbell, clave, woodblock, "
        "wood block, guiro, cabasa, maraca, djembe, tabla, timbale, rimshot, rim shot"
    ),
    ("Drums", "Full Loop"): "breakbeat, drum break, drum loop, drum beat, top loop",
    ("Bass", None): "bass",
    ("Bass", "808/Sub"): "808 bass, bass 808, sub bass, bass sub, subbass, 808 sub",
    ("Bass", "Synth Bass"): "synth bass, bass synth, reese bass, acid bass",
    ("Bass", "Bass Guitar"): "bass guitar, electric bass, slap bass",
    ("Synth", None): "synth, synthesizer",
    ("Keys", None): "piano, epiano, rhodes, wurlitzer, organ, clavinet, harpsichord",
    ("Guitar", None): "guitar, gtr, guitar string",
    ("Strings", None): "string, violin, viola, cello, contrabass, double bass",
    ("Brass/Wind", None): (
        "brass, woodwind, trumpet, trombone, bass trombone, tuba, bass tuba, french horn, sax, "
        "saxophone, flute, bass flute, clarinet, bass clarinet, oboe, bassoon"
    ),
    ("Vocals", None): (
        "vocal, vox, voice, vocalist, singer, singing, sung, rapper, rapping, choir, choral, "
        "acapella, acappella, a cappella, acapela, adlib, ad lib, "
        "vocalloop, voxloop, femalevocal, malevocal, leadvocal, backingvocal"
    ),
    ("Vocals", "Phrase"): "vocal phrase, vox phrase",
    ("Vocals", "Chop"): "vocal chop, vox chop, vocalchop, voxchop",
    ("Vocals", "Spoken"): "spoken, spoken word, speech, speech synthesizer, narration, narrator",
    ("FX", "Riser"): "riser, uplifter",
    ("FX", "Sweep"): "whoosh, downlifter",
    ("FX", "Foley"): "foley",
}

# These also describe other sounds ("Guitar Pluck", "808 Snare"), so a clear word beats them.
VAGUE_WORDS: dict[Label, str] = {
    ("Drums", "Cymbal"): "crash, ride",
    ("Drums", "Percussion"): "snap, rim",
    ("Bass", "808/Sub"): "808, sub",
    ("Bass", "Synth Bass"): "reese",
    ("Synth", "Lead"): "lead",
    ("Synth", "Pad"): "pad",
    ("Synth", "Pluck"): "pluck",
    ("Synth", "Stab/Chord"): "stab, chord",
    ("Brass/Wind", None): "horn",
    ("Vocals", None): (
        "vocoder, talkbox, chant, chanting, humming, shout, shouting, yell, yelling, scream, "
        "screaming, laugh, laughing, laughter, giggle, giggling, chuckle, "
        "hey, ooh, oooh, aah, ahh, yeah"
    ),
    ("Vocals", "Spoken"): "talking, whisper, whispering, conversation",
    ("FX", None): "fx, sfx",
    ("FX", "Impact"): "impact, explosion",
    ("FX", "Sweep"): "sweep",
    ("FX", "Texture"): "texture, ambience, atmosphere, drone",
}

# Genres, gear and noises that contain an instrument's name.
MISLEADING_WORDS = (
    "drum and bass, drum n bass, drum bass, future bass, bass house, bass music, tr 808, mc 808, "
    "car horn, air horn, train horn, fog horn, car crash, laughing gull"
)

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
