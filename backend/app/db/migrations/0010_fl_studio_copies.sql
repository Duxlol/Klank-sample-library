-- Files the app copied for FL Studio's browser. Saved projects may use them, so the app never
-- renames or deletes one, and a deleted collection leaves its copies here.
CREATE TABLE fl_studio_copies (
    id INTEGER PRIMARY KEY,
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    collection_id INTEGER REFERENCES collections (id) ON DELETE SET NULL,
    -- The folder that FL Studio was given. The copy is in a subfolder of it.
    folder TEXT NOT NULL,
    subfolder TEXT NOT NULL COLLATE NOCASE,
    filename TEXT NOT NULL COLLATE NOCASE,
    UNIQUE (folder, subfolder, filename)
) STRICT;

CREATE INDEX fl_studio_copies_sample_id ON fl_studio_copies (sample_id);
CREATE INDEX fl_studio_copies_collection_id ON fl_studio_copies (collection_id);
