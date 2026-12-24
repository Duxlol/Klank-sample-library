CREATE TABLE samples (
    id INTEGER PRIMARY KEY,
    sha256 TEXT NOT NULL UNIQUE CHECK (length(sha256) = 64),
    filename TEXT NOT NULL,
    duration_ms INTEGER,
    sample_rate INTEGER,
    channels INTEGER,
    file_size INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'analyzed', 'failed')),
    error TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
) STRICT;

-- One sound can sit in several places. Each copy goes missing on its own.
CREATE TABLE sample_locations (
    id INTEGER PRIMARY KEY,
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    filepath TEXT NOT NULL UNIQUE,
    is_missing INTEGER NOT NULL DEFAULT 0 CHECK (is_missing IN (0, 1))
) STRICT;

CREATE INDEX sample_locations_sample_id ON sample_locations (sample_id);

CREATE TABLE sources (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    source_url TEXT,
    title TEXT,
    author TEXT,
    license_id TEXT NOT NULL DEFAULT 'unknown',
    license_url TEXT,
    license_evidence TEXT,
    retrieved_at TEXT
) STRICT;

-- Separate from locations, because a duplicate that was never saved still needs its credit.
CREATE TABLE sample_sources (
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    source_id INTEGER NOT NULL REFERENCES sources (id),
    PRIMARY KEY (sample_id, source_id)
) STRICT, WITHOUT ROWID;

CREATE INDEX sample_sources_source_id ON sample_sources (source_id);

CREATE TABLE analysis (
    sample_id INTEGER PRIMARY KEY REFERENCES samples (id) ON DELETE CASCADE,
    sample_type TEXT NOT NULL DEFAULT 'unknown'
        CHECK (sample_type IN ('one_shot', 'loop', 'unknown')),
    bpm REAL CHECK (bpm > 0),
    bpm_confidence REAL CHECK (bpm_confidence BETWEEN 0 AND 1),
    key_root TEXT
        CHECK (key_root IN ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')),
    key_mode TEXT CHECK (key_mode IN ('major', 'minor')),
    key_confidence REAL CHECK (key_confidence BETWEEN 0 AND 1),
    category TEXT,
    sub_category TEXT,
    category_confidence REAL CHECK (category_confidence BETWEEN 0 AND 1),
    peak_db REAL,
    loudness REAL,
    analysis_version TEXT NOT NULL,
    CHECK ((key_root IS NULL) = (key_mode IS NULL))
) STRICT;

-- A NULL value is a correction too: "this sound has no BPM".
CREATE TABLE user_overrides (
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    field TEXT NOT NULL
        CHECK (field IN ('sample_type', 'bpm', 'key_root', 'key_mode', 'category', 'sub_category')),
    value TEXT,
    PRIMARY KEY (sample_id, field)
) STRICT, WITHOUT ROWID;

CREATE TABLE tags (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL COLLATE NOCASE UNIQUE
) STRICT;

CREATE TABLE sample_tags (
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    origin TEXT NOT NULL CHECK (origin IN ('source', 'filename', 'model', 'user')),
    PRIMARY KEY (sample_id, tag_id, origin)
) STRICT, WITHOUT ROWID;

CREATE INDEX sample_tags_tag_id ON sample_tags (tag_id);

CREATE TABLE embeddings (
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    vector BLOB NOT NULL,
    PRIMARY KEY (sample_id, model_id)
) STRICT;

CREATE TABLE collections (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
) STRICT;

CREATE TABLE collection_samples (
    collection_id INTEGER NOT NULL REFERENCES collections (id) ON DELETE CASCADE,
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    PRIMARY KEY (collection_id, sample_id)
) STRICT, WITHOUT ROWID;

CREATE INDEX collection_samples_sample_id ON collection_samples (sample_id);
