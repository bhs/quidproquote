"""Turns judged articles into the coverage table, the rejection tally and the instance list."""
from collections import Counter, defaultdict


def aggregate(judged, roster):
    """Per-jurisdiction coverage, rejection reasons, and the kept instances."""
    kept, reasons = [], Counter()
    coverage = defaultdict(lambda: {"articles": set(), "outlets": Counter(), "officials": Counter(), "kept": 0})
    state = Counter(j["service_text"] for j in judged)
    checked = Counter(j["checked_against"] for j in judged)
    for j in judged:
        for why in j["article_reasons"]:
            reasons[why.split(":")[0]] += 1
        for q in j["quotes"]:
            for why in q["reasons"]:
                reasons[why.split(":")[0]] += 1
            if q.get("on_roster"):
                row = coverage[q["jurisdiction"]]
                row["articles"].add(j["url"])
                row["officials"][q["speaker"]] += 1
            if q["kept"]:
                coverage[q["jurisdiction"]]["kept"] += 1
                kept.append({"article": j, "quote": q})
    # outlets are counted once per article
    for j in judged:
        seen = {q["jurisdiction"] for q in j["quotes"] if q.get("on_roster")}
        for place in seen:
            coverage[place]["outlets"][j["outlet"] or "(unnamed)"] += 1
    return {"kept": kept, "reasons": reasons, "coverage": coverage, "service_text": state, "checked_against": checked}


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _verification(article, quote):
    v = quote.get("verification") or {}
    where = {"newsdata_content": "full text returned by Newsdata.io",
             "publisher_page": "the publisher's own page, read at the article link"}.get(v.get("source"), v.get("source"))
    if not v.get("verified"):
        return "no"
    also = {True: "; the publisher's own page prints them in quotation marks too",
            False: "; the publisher's own page could not confirm them"}.get(v.get("also_on_publisher_page"), "")
    return "yes, in %s (%d characters); the words stand between quotation marks at character %d%s" % (
        where, v["text_chars"], v["offset"], also)


def render_markdown(summary, agg, roster):
    out = ["# News quotations trial: results", ""]
    out.append("Run facts: %(requests)s search requests; %(articles)s distinct articles; %(pages)s publisher pages fetched; "
               "%(credits)s." % summary)
    out += ["", "## What the service returned for article text", ""]
    out += ["| Service text | Articles |", "|---|---|"]
    for key, n in sorted(agg["service_text"].items()):
        out.append("| %s | %d |" % (key, n))
    out += ["", "| Quote checked against | Articles |", "|---|---|"]
    for key, n in sorted(agg["checked_against"].items()):
        out.append("| %s | %d |" % (key, n))
    out += ["", "## Kept quotes (%d)" % len(agg["kept"]), ""]
    for i, item in enumerate(agg["kept"], 1):
        a, q = item["article"], item["quote"]
        date = a["date_page"] or a["date_service"]
        out += ["### %d. %s, %s of %s" % (i, q["speaker"], q["title"], q["jurisdiction"]), "",
                "- Exact words: \"%s\"" % q["quote"],
                "- Role as the article gives it: %s" % q["role_phrase"],
                "- Date: %s (%s)" % (date, "page" if a["date_page"] else "service publication date"),
                "- Outlet: %s; link: %s" % (a["outlet"], a["url"]),
                "- Checked against the article's full text: %s" % _verification(a, q),
                "- Context: %s" % q["context"], ""]
    out += ["## Coverage by jurisdiction (articles with a quote of a listed official)", "",
            "| Jurisdiction | Articles | Kept quotes | Outlets (articles) | Officials quoted |", "|---|---|---|---|---|"]
    for place in sorted(agg["coverage"]):
        row = agg["coverage"][place]
        outlets = ", ".join("%s (%d)" % kv for kv in row["outlets"].most_common())
        officials = ", ".join("%s (%d)" % kv for kv in row["officials"].most_common())
        out.append("| %s | %d | %d | %s | %s |" % (_cell(place), len(row["articles"]), row["kept"], _cell(outlets), _cell(officials)))
    listed = sorted({p["jurisdiction"] for p in roster} - set(agg["coverage"]))
    if listed:
        out += ["", "Listed jurisdictions with no article quoting a listed official: " + ", ".join(listed) + "."]
    out += ["", "## Why articles and quotes fell short", "", "| Reason | Count |", "|---|---|"]
    for why, n in agg["reasons"].most_common():
        out.append("| %s | %d |" % (why, n))
    return "\n".join(out) + "\n"


def render_rejects(judged):
    """Every article that yielded no kept quote, with each reason."""
    out = ["# Articles that fell short", "", "| Outlet | Article | Why |", "|---|---|---|"]
    for j in judged:
        if any(q["kept"] for q in j["quotes"]):
            continue
        why = list(j["article_reasons"])
        for q in j["quotes"]:
            why.append("%s: %s" % (q["speaker"], ", ".join(q["reasons"])))
        out.append("| %s | [%s](%s) | %s |" % (_cell(j["outlet"]), _cell(j["title"][:90]), j["url"], _cell("; ".join(why))))
    return "\n".join(out) + "\n"
