-- When a person approved a pairing. Listening to the recording is optional and kept apart, in recording_checked: a card
-- can be reviewed by a person without it. NULL means that no person has decided on it (published automatically, or waiting).

ALTER TABLE pairings ADD COLUMN person_reviewed_at TIMESTAMP;
UPDATE pairings SET person_reviewed_at = recording_checked_at WHERE recording_checked = 1;
