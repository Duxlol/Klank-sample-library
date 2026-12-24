-- Measured so that players can skip it. The audio file itself is never trimmed.
ALTER TABLE analysis ADD COLUMN leading_silence_ms INTEGER;
ALTER TABLE analysis ADD COLUMN trailing_silence_ms INTEGER;
