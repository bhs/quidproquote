-- Corrections to the admin coverage table (coverage.py).
--
-- coverage_corrections: one row per jurisdiction and column the maintainer has corrected. The survey's own value stays
-- in the survey data (data/coverage.json) and is shown under the correction; this row only sits over it. `jurisdiction`
-- is the row's key in that file, `column_name` one of its columns. `status` is how known the corrected value is, and
-- `source_url` the page the maintainer took it from (required: a correction without a source is not saved). Every
-- change (set, replaced, removed) is also written to audit_log with the cell as it was before.

CREATE TABLE coverage_corrections (
    id           INTEGER PRIMARY KEY,
    jurisdiction TEXT NOT NULL,
    column_name  TEXT NOT NULL CHECK (column_name IN ('roster', 'meetings', 'filing', 'gifts', 'news')),
    status       TEXT NOT NULL CHECK (status IN ('known', 'partly_known', 'not_seen')),
    value        TEXT NOT NULL,
    source_url   TEXT NOT NULL,
    note         TEXT NOT NULL DEFAULT '',
    corrected_by TEXT NOT NULL,
    corrected_at TIMESTAMP NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    UNIQUE (jurisdiction, column_name)
);
