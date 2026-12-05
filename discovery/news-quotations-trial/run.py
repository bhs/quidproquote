"""Searches news through the Newsdata.io account for quotes of Bay Area officials and prints what it found.

Reads NEWSDATA_API_KEY (required; the run stops with an error without it). Optional settings:
NEWSDATA_BASE_URL (default: the version 2 news endpoint), NEWSDATA_MAX_REQUESTS (default 60 searches: the grouped queries, then one per official),
NEWSDATA_PAGES (result pages per query, default 2), NEWSDATA_MAX_PAGE_FETCHES (publisher pages read, default 80),
NEWSDATA_FROM_DATE (YYYY-MM-DD, optional), NEWSDATA_PAGE_BUDGET_S (seconds spent reading publisher pages, default 240).
"""
import json
import os
import sys
import time
from pathlib import Path

import newsdata_lib as nd
import report_lib

HERE = Path(__file__).resolve().parent


def load_roster():
    return json.loads((HERE / "data" / "roster.json").read_text())["officials"]


def collect(api_key, roster, base, max_requests, pages, from_date, search=nd.search):
    """Run the queries; returns (articles by url, per-query log, requests used)."""
    articles, log, used = {}, [], 0
    for item in nd.build_queries(roster) + nd.build_official_queries(roster):
        page = None
        for _ in range(pages):
            if used >= max_requests:
                return articles, log, used
            extra = {"from_date": from_date} if from_date else {}
            data = search(api_key, item["q"], base=base, page=page, extra=extra)
            used += 1
            results = data.get("results") or []
            log.append({"jurisdiction": item["jurisdiction"], "q": item["q"], "returned": len(results),
                        "total_results": data.get("total_results", data.get("totalResults"))})
            for raw in results:
                art = nd.normalise_article(raw)
                key = art["url"] or art["id"]
                if key and key not in articles:
                    articles[key] = art
            page = data.get("next_page") or data.get("nextPage")
            if not page:
                break
            time.sleep(0.3)
    return articles, log, used


def main():
    api_key = os.environ.get("NEWSDATA_API_KEY", "").strip()
    if not api_key:
        sys.exit("NEWSDATA_API_KEY is not set: the trial searches through the owner's Newsdata.io account.")
    roster = load_roster()
    base = os.environ.get("NEWSDATA_BASE_URL", nd.DEFAULT_BASE)
    articles, log, used = collect(
        api_key, roster, base, int(os.environ.get("NEWSDATA_MAX_REQUESTS", "60")),
        int(os.environ.get("NEWSDATA_PAGES", "2")), os.environ.get("NEWSDATA_FROM_DATE", ""))
    fetch_cap, fetched, judged = int(os.environ.get("NEWSDATA_MAX_PAGE_FETCHES", "80")), 0, []
    deadline = time.monotonic() + int(os.environ.get("NEWSDATA_PAGE_BUDGET_S", "240"))
    for art in articles.values():
        page = None
        if nd.full_text_state(art) != "full" and art["url"] and fetched < fetch_cap and time.monotonic() < deadline:
            fetched += 1
            try:
                page = nd.fetch_page(art["url"], timeout=15)
            except Exception as err:  # the page is recorded as unreadable, the article as unchecked
                art["page_error"] = "%s: %s" % (type(err).__name__, err)
        j = nd.evaluate_article(art, page, roster)
        if page is None and art["url"] and fetched < fetch_cap and any(q["kept"] for q in j["quotes"]):
            fetched += 1  # a kept quote on the service's own text: read the publisher's page for its date and a second look
            try:
                nd.confirm_on_page(j, nd.fetch_page(art["url"], timeout=15))
            except Exception as err:
                j["article_reasons"].append("page_unreadable_for_date: %s: %s" % (type(err).__name__, err))
        if art.get("page_error"):
            j["article_reasons"].append("page_unreadable: " + art["page_error"])
        judged.append(j)
    agg = report_lib.aggregate(judged, roster)
    summary = {"requests": used, "articles": len(articles), "pages": fetched,
               "credits": "one credit per request on the plan's own meter"}
    (HERE / "data" / "queries.json").write_text(json.dumps(log, indent=1))
    (HERE / "data" / "judged.json").write_text(json.dumps(judged, indent=1, ensure_ascii=False))
    markdown = report_lib.render_markdown(summary, agg, roster)
    rejects = report_lib.render_rejects(judged)
    (HERE / "results.md").write_text(markdown)
    (HERE / "rejected-articles.md").write_text(rejects)
    print(markdown)
    print(rejects)


if __name__ == "__main__":
    main()
