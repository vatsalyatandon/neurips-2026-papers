#!/usr/bin/env python3
"""Reproduce the NeurIPS 2026 papers dataset (metadata only, no PDFs).

Sources (all public, neurips.cc):
  1. Official "Downloads" export  https://neurips.cc/Downloads/2026  (POST form, JSON, posters)
       -> title, authors+affiliations (flat string), abstract, virtual page URL.
  2. Schedule feed used by the official papers page
       https://neurips.cc/static/virtual/data/neurips-2026-orals-posters.json
       -> track (via sourceurl), decision, primary area (topic), OpenReview forum URL,
          session/time, oral events, project URL, structured authors.
     NOTE: neurips.cc/robots.txt lists "Disallow: /static". This is a single-file
     download (not a crawl), but be aware of it before re-running.
  3. For the few papers present in (1) but missing from (2), the paper's own
     neurips.cc/virtual page is read for author names (JSON-LD).

OpenReview's API (api2.openreview.net) currently answers anonymous requests with a
bot "challenge" (HTTP 403), so it is NOT used.

Usage: python3 scripts/fetch.py [--cache DIR]     then: python3 scripts/build_docs.py
"""
import argparse, csv, html, json, os, re, sys, time
import urllib.request, urllib.parse, urllib.error, http.cookiejar

UA = "neurips-2026-metadata-repo/1.0 (research metadata collection; polite, rate-limited)"
BASE = "https://neurips.cc"
FEED = BASE + "/static/virtual/data/neurips-2026-orals-posters.json"
DL = BASE + "/Downloads/2026"
SLEEP = 2.0

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-Agent", UA)]


def req(url, data=None, headers=None, timeout=600, tries=6):
    delay = 5
    for i in range(tries):
        try:
            r = urllib.request.Request(url, data=data, headers=headers or {})
            with opener.open(r, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 504) and i < tries - 1:
                ra = e.headers.get("Retry-After")
                time.sleep(int(ra) if ra and ra.isdigit() else delay)
                delay *= 2
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
            time.sleep(delay); delay *= 2
    raise RuntimeError("unreachable")


def get_export(cache):
    p = os.path.join(cache, "export.json")
    if os.path.exists(p):
        return json.load(open(p))
    page = req(DL).decode()
    tok = re.search(r'csrfmiddlewaretoken" value="([^"]+)"', page).group(1)
    time.sleep(SLEEP)
    body = urllib.parse.urlencode({"csrfmiddlewaretoken": tok, "format": "5", "posters": "on",
                                   "resource": "0", "submitaction": "Download Data"}).encode()
    raw = req(DL, data=body, headers={"Referer": DL})
    open(p, "wb").write(raw)
    return json.loads(raw)


def get_feed(cache):
    p = os.path.join(cache, "feed.json")
    if not os.path.exists(p):
        open(p, "wb").write(req(FEED))
    return json.load(open(p))["results"]


def page_authors(eid):
    """Fallback: author names from the paper's virtual page JSON-LD."""
    t = req(f"{BASE}/virtual/2026/poster/{eid}").decode("utf8", "replace")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    if not m:
        return []
    try:
        return [a["name"] for a in json.loads(m.group(1)).get("author", [])]
    except Exception:
        return []


TRACKS = [
    ("NeurIPS.cc/2026/Conference", "Main Track"),
    ("NeurIPS.cc/2026/Evaluations_and_Datasets_Track", "Datasets & Benchmarks"),
    ("NeurIPS.cc/2026/Position_Paper_Track", "Position Papers"),
    ("journal-track", "Journal-to-Conference Track"),
    ("bridging-the-future", "Bridging the Future"),
    ("mlrc", "ML Reproducibility Challenge"),
]
CORE = {"Main Track", "Datasets & Benchmarks", "Position Papers"}


def track_of(src):
    for k, v in TRACKS:
        if k in (src or ""):
            return v
    return ""


def ptype(decision, oral):
    d = (decision or "").lower()
    if oral or "oral" in d:
        return "Oral"
    if "spotlight" in d:
        return "Spotlight"
    return "Poster"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(os.path.dirname(__file__), ".cache"))
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    out = os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(out, exist_ok=True)

    export = get_export(a.cache)
    time.sleep(SLEEP)
    feed = get_feed(a.cache)
    print(f"export rows: {len(export)}  feed rows: {len(feed)}")

    posters = {}
    orals = {}
    for e in feed:
        if e.get("eventtype") == "Oral":
            orals[e["id"]] = e
        else:
            posters.setdefault(e["id"], e)  # the feed repeats a few rows
    oral_by_forum = {e["paper_url"]: e for e in orals.values() if e.get("paper_url")}
    oral_by_title = {e["name"].strip().lower(): e for e in orals.values()}

    rows, missing_feed = [], []
    for x in export:
        eid = int(x["virtualsite_url"].rstrip("/").rsplit("/", 1)[1])
        f = posters.get(eid)
        rec = {
            "id": eid,
            "title": html.unescape(x["name"]).strip(),
            "abstract": html.unescape(x.get("abstract") or "").strip(),
            "authors_raw": html.unescape(x.get("speakers/authors") or ""),
            "neurips_url": x["virtualsite_url"],
        }
        if f is None:
            missing_feed.append(rec)
            rec.update(authors=[], affiliations=[], track="", decision="", presentation_type="",
                       primary_area="", keywords="", openreview_url="", pdf_url="", project_url="",
                       poster_session="", poster_start="", oral_url="", oral_session="")
        else:
            o = oral_by_forum.get(f.get("paper_url")) if f.get("paper_url") else None
            o = o or oral_by_title.get(rec["title"].lower())
            rec.update(
                authors=[html.unescape(u["fullname"]) for u in f["authors"]],
                affiliations=[html.unescape(u.get("institution") or "") for u in f["authors"]],
                track=track_of(f.get("sourceurl")),
                decision=f.get("decision") or "",
                presentation_type=ptype(f.get("decision"), o is not None),
                primary_area=(f.get("topic") or ""),
                keywords="; ".join(f.get("keywords") or []),
                openreview_url=f.get("paper_url") or "",
                pdf_url="",
                project_url=f.get("url") or "",
                poster_session=f.get("session") or "",
                poster_start=f.get("starttime") or "",
                oral_url=(BASE + o["virtualsite_url"]) if o else "",
                oral_session=(o.get("session") or "") if o else "",
            )
            if rec["openreview_url"]:
                fid = rec["openreview_url"].split("id=")[-1]
                rec["pdf_url"] = f"https://openreview.net/pdf?id={fid}"  # standard OpenReview pattern (derived)
        rows.append(rec)

    for rec in missing_feed:
        time.sleep(SLEEP)
        names = page_authors(rec["id"])
        rec["authors"] = [html.unescape(n) for n in names]
        rec["affiliations"] = [""] * len(names)
        print("feed-missing, filled authors from page:", rec["id"], rec["title"][:60])

    rows.sort(key=lambda r: r["id"])
    json.dump(rows, open(os.path.join(out, "papers.json"), "w"), ensure_ascii=False, indent=1)
    cols = ["id", "title", "authors", "affiliations", "track", "presentation_type", "decision", "primary_area",
            "keywords", "openreview_url", "pdf_url", "neurips_url", "oral_url", "project_url",
            "poster_session", "poster_start", "oral_session", "abstract"]
    with open(os.path.join(out, "papers.csv"), "w", newline="", encoding="utf8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            r2 = dict(r)
            r2["authors"] = "; ".join(r["authors"])
            r2["affiliations"] = "; ".join(r["affiliations"])
            w.writerow({c: r2.get(c, "") for c in cols})
    print("wrote", len(rows), "papers;", len(missing_feed), "were missing from the feed")


if __name__ == "__main__":
    main()
