-- One row per imported folder. Importing the folder again reuses its row.
CREATE TABLE imports (
    id INTEGER PRIMARY KEY,
    folder TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'stopped', 'finished', 'failed')),
    error TEXT,
    files_total INTEGER,
    files_done INTEGER NOT NULL DEFAULT 0,
    files_added INTEGER NOT NULL DEFAULT 0
) STRICT;

-- These files have no row in samples, because there is no sound to list.
CREATE TABLE import_failures (
    import_id INTEGER NOT NULL REFERENCES imports (id) ON DELETE CASCADE,
    filepath TEXT NOT NULL,
    error TEXT NOT NULL,
    PRIMARY KEY (import_id, filepath)
) STRICT, WITHOUT ROWID;

-- With the file size, this shows whether a file changed without reading all of it again.
ALTER TABLE sample_locations ADD COLUMN modified_ns INTEGER;
