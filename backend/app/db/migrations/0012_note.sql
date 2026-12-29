-- For a sound with just a note, such as an 808. key_root and key_mode only exist together, and older
-- versions of Klank read the shared library's list into them, so the note has a column of its own.
ALTER TABLE analysis ADD COLUMN note TEXT
    CHECK (note IN ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'));
