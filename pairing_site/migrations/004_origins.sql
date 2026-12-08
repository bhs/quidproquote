-- Where readers come from, and how many different readers there are each day.
--
-- origin_counts: one row per card, week (its Monday, UTC), kind and name, holding how many arrivals were counted.
-- kind 'origin' is the host of the referring page (lowercase, no www; never the full address), 'tag' a ?from= tag
-- of letters, digits, '_' and '-', 'none' an arrival that sent neither (name holds the line's label) and 'crawler'
-- a request from a known crawler or link preview (name holds the line's label).
--
-- daily_visitors / daily_salt: the working data of one day's distinct count. A visitor is stored only as a hash of
-- address, browser and that day's random salt; the hashes and the salt of a day are deleted once the day is over
-- (origins.roll_over), so no hash can be matched to a visitor again. Neither address nor browser is stored.
--
-- daily_counts: what stays of a day: the number of distinct visitors ('visitors') and the number of requests from
-- crawlers and link previews ('crawlers').
--
-- feedback.demo: 1 on the fictional entries the seed writes; the weekly report leaves them out of every count.

CREATE TABLE origin_counts (
    pairing_id INTEGER NOT NULL REFERENCES pairings (id),
    week_start DATE NOT NULL,
    kind       TEXT NOT NULL CHECK (kind IN ('origin', 'tag', 'none', 'crawler')),
    name       TEXT NOT NULL DEFAULT '',
    views      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (pairing_id, week_start, kind, name)
);

CREATE TABLE daily_salt (
    day  DATE PRIMARY KEY,
    salt TEXT NOT NULL
);

CREATE TABLE daily_visitors (
    day  DATE NOT NULL,
    hash TEXT NOT NULL,
    PRIMARY KEY (day, hash)
);

CREATE TABLE daily_counts (
    day      DATE NOT NULL,
    kind     TEXT NOT NULL CHECK (kind IN ('visitors', 'crawlers')),
    visitors INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, kind)
);

ALTER TABLE feedback ADD COLUMN demo BOOLEAN NOT NULL DEFAULT 0;
