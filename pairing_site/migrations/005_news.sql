-- News articles that name an official, found through Newsdata.io (see news.py).
--
-- Only what the site shows is kept: title, outlet, link, publication time, the officials named (a JSON list of
-- names) and at most one short quotation with its speaker (both empty when none passed the checks). The article's
-- text is never stored. `id` is the service's own article id; `retrieved` is the day the worker first saw it.

CREATE TABLE news_articles (
    id            TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    outlet        TEXT NOT NULL,
    url           TEXT NOT NULL UNIQUE,
    published_at  TIMESTAMP NOT NULL,
    officials     JSON_TEXT NOT NULL CHECK (json_valid(officials)),
    quote         TEXT NOT NULL DEFAULT '',
    quote_speaker TEXT NOT NULL DEFAULT '',
    retrieved     DATE NOT NULL
);
CREATE INDEX news_articles_published_idx ON news_articles (published_at DESC);
