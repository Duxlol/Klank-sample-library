-- The words of each sound's file name, tags and authors. Only the index is kept, not the text.
CREATE VIRTUAL TABLE search_words USING fts5(
    words, content = '', contentless_delete = 1, prefix = '1 2 3',
    tokenize = 'unicode61 remove_diacritics 2'
);

-- Sounds whose words changed. They are indexed together later, because a sound gets its tags one at
-- a time. No foreign key, so that a deleted sound can still be removed from the index.
CREATE TABLE search_outdated (sample_id INTEGER PRIMARY KEY) STRICT;

INSERT INTO search_outdated SELECT id FROM samples;

CREATE TRIGGER samples_added AFTER INSERT ON samples BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (new.id);
END;
CREATE TRIGGER samples_renamed AFTER UPDATE OF filename ON samples BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (new.id);
END;
CREATE TRIGGER samples_deleted AFTER DELETE ON samples BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (old.id);
END;
CREATE TRIGGER sample_tags_added AFTER INSERT ON sample_tags BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (new.sample_id);
END;
CREATE TRIGGER sample_tags_deleted AFTER DELETE ON sample_tags BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (old.sample_id);
END;
CREATE TRIGGER sample_sources_added AFTER INSERT ON sample_sources BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (new.sample_id);
END;
CREATE TRIGGER sample_sources_deleted AFTER DELETE ON sample_sources BEGIN
    INSERT OR IGNORE INTO search_outdated VALUES (old.sample_id);
END;
