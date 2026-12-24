-- The list is sorted by name. Without this, every page sorts the whole library first.
CREATE INDEX samples_filename ON samples (filename COLLATE NOCASE, id);
