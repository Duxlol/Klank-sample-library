-- The loudest point in each slice of the sound, one byte per slice from 0 to 255.
CREATE TABLE waveforms (
    sample_id INTEGER PRIMARY KEY REFERENCES samples (id) ON DELETE CASCADE,
    peaks BLOB NOT NULL
) STRICT;
