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
    ("Drums", "Kick"): "kick, kick drum, bass drum, bd, bassdrum, hardkick, kik",
    ("Drums", "Snare"): "snare, snare drum, snr, sd",
    ("Drums", "Clap"): "clap, handclap, hand clap",
    ("Drums", "Hi-Hat"): "hat, hihat, hi hat, hh",
    ("Drums", "Cymbal"): "cymbal, crash cymbal, ride cymbal",
    ("Drums", "Tom"): "tom, tom tom, floor tom",
    ("Drums", "Percussion"): (
        "perc, percussion, shaker, tambourine, bongo, conga, cowbell, clave, woodblock, "
        "wood block, guiro, cabasa, maraca, djembe, tabla, timbale, rimshot, rim shot, "
        "cajon, taiko, agogo, castanet, timpani, gong, kalimba, glockenspiel, xylophone, "
        "marimba, vibraphone, sleigh bell"
    ),
    ("Drums", "Full Loop"): "breakbeat, drum break, drum loop, drumloop, drum beat, top loop",
    ("Bass", None): "bass",
    ("Bass", "808/Sub"): "808 bass, bass 808, sub bass, bass sub, subbass, 808 sub",
    ("Bass", "Synth Bass"): "synth bass, bass synth, reese bass, acid bass",
    ("Bass", "Bass Guitar"): "bass guitar, electric bass, slap bass",
    ("Synth", None): "synth, synthesizer",
    ("Keys", None): (
        "piano, epiano, rhodes, wurlitzer, organ, clavinet, harpsichord, celesta, accordion, "
        "harmonium"
    ),
    ("Guitar", None): "guitar, gtr, guitar string, banjo, mandolin, ukulele",
    ("Strings", None): "string, violin, viola, cello, contrabass, double bass, harp",
    ("Brass/Wind", None): (
        "brass, woodwind, trumpet, trombone, bass trombone, tuba, bass tuba, french horn, sax, "
        "saxophone, flute, bass flute, clarinet, bass clarinet, oboe, bassoon, "
        "harmonica, ocarina, bagpipe, didgeridoo, flugelhorn"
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
    ("FX", "Foley"): "footstep",
    ("FX", "Sweep"): "sweep",
    ("FX", "Texture"): "texture, ambience, atmosphere, drone",
}

# Genres, gear and noises that contain an instrument's name.
MISLEADING_WORDS = (
    "drum and bass, drum n bass, drum bass, future bass, bass house, bass music, tr 808, mc 808, "
    "car horn, air horn, train horn, fog horn, car crash, laughing gull, "
    "blues harp, sd card"
)
