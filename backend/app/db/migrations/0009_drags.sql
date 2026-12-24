-- One row for each time a sound was dragged out of the app. A higher id is a later drag.
CREATE TABLE drags (
    id INTEGER PRIMARY KEY,
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    dragged_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
) STRICT;

CREATE INDEX drags_sample_id ON drags (sample_id);
