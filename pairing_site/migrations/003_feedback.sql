-- Reporter feedback and the weekly view tally.
--
-- feedback: what a visitor sends from a card page (pairing_id is that card) or from the front page (pairing_id is
-- NULL: general feedback). `area` is what a correction is about and stays NULL for the other kinds. `outlet` and
-- `reply_method` are optional and empty when not given; the reply method is only ever shown to the maintainer.
-- `status` starts as 'new'; the maintainer moves it to 'acted' or 'dismissed' (each decision is in audit_log).
-- Nothing identifying the sender (address, browser) is stored.
--
-- page_views: one row per card and week, holding how many times the card's page was opened that week. A week starts
-- on its Monday (UTC); week_start is that date. No visitor, address, referrer or browser is kept.

CREATE TABLE feedback (
    id           INTEGER PRIMARY KEY,
    pairing_id   INTEGER REFERENCES pairings (id),
    kind         TEXT NOT NULL CHECK (kind IN ('correction', 'request', 'other')),
    area         TEXT CHECK (area IN ('speaker_credit', 'quote_text', 'meeting_or_date', 'money', 'donor_page', 'other')),
    message      TEXT NOT NULL,
    outlet       TEXT NOT NULL DEFAULT '',
    reply_method TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'acted', 'dismissed')),
    created_at   TIMESTAMP NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    decided_at   TIMESTAMP
);
CREATE INDEX feedback_status_idx ON feedback (status, created_at);

CREATE TABLE page_views (
    pairing_id INTEGER NOT NULL REFERENCES pairings (id),
    week_start DATE NOT NULL,
    views      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (pairing_id, week_start)
);
