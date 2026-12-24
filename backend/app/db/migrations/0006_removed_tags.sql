-- Tags the user took off a sound.
CREATE TABLE removed_tags (
    sample_id INTEGER NOT NULL REFERENCES samples (id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
    PRIMARY KEY (sample_id, tag_id)
) STRICT, WITHOUT ROWID;

-- Importing or analyzing a sound again would otherwise bring its removed tags back.
CREATE TRIGGER removed_tags_stay_removed BEFORE INSERT ON sample_tags
WHEN new.origin <> 'user' AND EXISTS (
    SELECT 1 FROM removed_tags WHERE sample_id = new.sample_id AND tag_id = new.tag_id
) BEGIN
    SELECT RAISE(IGNORE);
END;
