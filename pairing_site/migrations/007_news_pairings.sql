-- A pairing's quote may come from a news article instead of a meeting. article_id then names the article in
-- news_articles; meeting_id is 0, first_stamp and recording_url are empty, and meeting_date holds the day the article
-- was published. NULL means the quote is from a meeting's transcript. For a news quote, recording_checked means that a
-- person compared the words with the article itself.

ALTER TABLE pairings ADD COLUMN article_id TEXT REFERENCES news_articles (id);
ALTER TABLE dropped_pairs ADD COLUMN article_id TEXT REFERENCES news_articles (id);
