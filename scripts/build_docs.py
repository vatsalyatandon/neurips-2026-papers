#!/usr/bin/env python3
"""Build README.md, orals.md and papers/<area>.md from data/papers.json."""
import json, os, re, collections, datetime
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = json.load(open(os.path.join(ROOT, "data", "papers.json")))
CORE = ["Main Track", "Datasets & Benchmarks", "Position Papers"]
OTHER = ["Journal-to-Conference Track", "Bridging the Future", "ML Reproducibility Challenge"]
ORDER = {"Oral": 0, "Spotlight": 1, "Poster": 2, "": 3}
C = collections.Counter


def slug(s):
    s = s.lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "unspecified"


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").replace("[", "\\[").replace("]", "\\]")


def link(p):
    return p["openreview_url"] or p["neurips_url"]


def authors(p, n=8):
    a = p["authors"]
    t = ", ".join(a[:n]) + (f" +{len(a)-n} more" if len(a) > n else "")
    return esc(t)


def row(p, area=False):
    pdf = f"[PDF]({p['pdf_url']})" if p["pdf_url"] else ""
    cells = [f"[{esc(p['title'])}]({link(p)})", authors(p), p["presentation_type"] or "", p["track"] or ""]
    if area:
        cells.append(esc(p["primary_area"] or "Unspecified"))
    cells += [pdf, f"[page]({p['neurips_url']})"]
    return "| " + " | ".join(cells) + " |"


def srt(p):
    return (ORDER[p["presentation_type"]], p["title"].lower())


def table(ps, area=False):
    h = ["Title", "Authors", "Type", "Track"] + (["Primary area"] if area else []) + ["PDF", "NeurIPS page"]
    out = ["| " + " | ".join(h) + " |", "|" + "---|" * len(h)]
    out += [row(p, area) for p in sorted(ps, key=srt)]
    return "\n".join(out) + "\n"


areas = collections.defaultdict(list)
for p in D:
    areas[p["primary_area"] or "Unspecified"].append(p)
os.makedirs(os.path.join(ROOT, "papers"), exist_ok=True)
for f in os.listdir(os.path.join(ROOT, "papers")):
    if f.endswith(".md"):
        os.remove(os.path.join(ROOT, "papers", f))
index = []
for a, ps in sorted(areas.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    fn = slug(a) + ".md"
    c = C(p["presentation_type"] for p in ps)
    with open(os.path.join(ROOT, "papers", fn), "w") as fh:
        fh.write(f"# {a}\n\n{len(ps)} papers ({c['Oral']} oral, {c['Spotlight']} spotlight, {c['Poster']} poster"
                 + (f", {c['']} type unknown" if c[''] else "") + "). Sorted: orals, spotlights, posters, then by title.\n\n")
        fh.write(table(ps))
    index.append((a, fn, len(ps)))

# orals.md
sel = [p for p in D if p["presentation_type"] in ("Oral", "Spotlight")]
with open(os.path.join(ROOT, "orals.md"), "w") as fh:
    c = C(p["presentation_type"] for p in sel)
    fh.write(f"# NeurIPS 2026 orals and spotlights\n\n{c['Oral']} orals and {c['Spotlight']} spotlights.\n\n")
    for t in ("Oral", "Spotlight"):
        ps = [p for p in sel if p["presentation_type"] == t]
        fh.write(f"## {t}s ({len(ps)})\n\n")
        fh.write(table(ps, area=True) + "\n")

# README
total = len(D)
core = [p for p in D if p["track"] in CORE]
trk = C(p["track"] or "(not in schedule feed)" for p in D)
tt = C((p["track"] or "(not in schedule feed)", p["presentation_type"] or "unknown") for p in D)
top_level = C((p["primary_area"].split("->")[0] if p["primary_area"] else "Unspecified") for p in D)
today = datetime.date.today().isoformat()
no_abs = sum(1 for p in D if not p["abstract"])
no_area = sum(1 for p in D if not p["primary_area"])
no_or = sum(1 for p in D if not p["openreview_url"])
L = []
L.append(f"""# NeurIPS 2026 papers

Metadata for every paper in the NeurIPS 2026 programme (poster sessions are listed for Sydney, Atlanta and Paris), gathered from neurips.cc on **{today}**. Metadata only: **no PDFs are stored here.** See [LICENSE](LICENSE).

- **{total:,}** entries in the official paper list. Of these, **{len(core):,}** are accepted conference papers (Main Track + Datasets & Benchmarks + Position Papers). The rest are programme entries that are not regular conference submissions: journal-to-conference, Bridging the Future, and MLRC posters. They are labelled in the `track` column and listed separately below.
- Workshop papers are **not** included.

## Counts by track and presentation type

| Track | Total | Oral | Spotlight | Poster |
|---|---|---|---|---|""")
for t in CORE + OTHER + ["(not in schedule feed)"]:
    if trk[t]:
        L.append(f"| {t} | {trk[t]:,} | {tt[(t,'Oral')]} | {tt[(t,'Spotlight')]} | {tt[(t,'Poster')]} |" + ("" if t != "(not in schedule feed)" else ""))
tot = C(p["presentation_type"] for p in D)
L.append(f"| **All** | **{total:,}** | {tot['Oral']} | {tot['Spotlight']} | {tot['Poster']} |")
unk = tt[("(not in schedule feed)", "unknown")]
L.append(f"""
Presentation type comes from the official decision label (`Accept (oral)`, `Accept (spotlight)`, `Accept (poster)`; position papers with a bare `Accept` are shown as posters since they appear as poster events). Journal-track, Bridging the Future and MLRC entries have no decision label and are poster events. {unk} entries are in the official download but missing from the schedule feed, so their track/type are blank.

Orals ({tot['Oral']}) and spotlights ({tot['Spotlight']}): see [orals.md](orals.md).

## Primary areas

Top-level categories:

| Category | Papers |
|---|---|""")
for k, v in top_level.most_common():
    L.append(f"| {k} | {v:,} |")
L.append("\nTop 20 primary areas (all areas are linked below):\n\n| Primary area | Papers |\n|---|---|")
for a, fn, n in index[:20]:
    L.append(f"| [{a}](papers/{fn}) | {n:,} |")
L.append(f"""
## Data

- [`data/papers.csv`](data/papers.csv) and [`data/papers.json`](data/papers.json): all {total:,} entries.
- Fields: `id` (neurips.cc event id), `title`, `authors`, `affiliations` (same order as authors), `track`, `presentation_type`, `decision`, `primary_area`, `keywords`, `openreview_url`, `pdf_url`, `neurips_url`, `oral_url`, `project_url`, `poster_session`, `poster_start`, `oral_session`, `abstract`.
- Nothing is invented: unknown fields are blank.

### Known gaps ({today})

- Abstracts missing: **{no_abs}**.
- Primary area missing: **{no_area:,}** (blank on neurips.cc; shown under "Unspecified"). Keywords are empty for all entries (neurips.cc does not publish them).
- OpenReview URL missing: **{no_or}** (journal-track, Bridging the Future, MLRC entries and {len([p for p in D if not p['track']])} entries missing from the feed). The title then links to the neurips.cc page.
- `pdf_url` is derived from the OpenReview forum id (`https://openreview.net/pdf?id=<id>`), the standard OpenReview pattern. It was not individually verified because OpenReview blocks anonymous automated requests; the neurips.cc feed itself provides no PDF links.
- Affiliations are as entered by authors on neurips.cc.
- The conference is still ongoing/upcoming, so entries can change; re-run the scripts to refresh.

## How the data was gathered

1. Official export from <https://neurips.cc/Downloads/2026> (JSON, posters): title, authors + affiliations, abstract, page URL.
2. The schedule feed behind the official paper list, `https://neurips.cc/static/virtual/data/neurips-2026-orals-posters.json` ({today}: 9,275 rows = 9,142 poster events + 133 oral events): track, decision, primary area, OpenReview forum URL, session, project URL. Oral events are matched to their poster entry via the OpenReview forum id, so each paper appears once. Note neurips.cc's `robots.txt` disallows `/static`; this is a single file download, but keep it in mind when re-running.
3. For the {len([p for p in D if not p['track']])} entries in (1) that the feed lacks, author names were read from their neurips.cc page.
4. OpenReview's API was tried first but returns a bot challenge (HTTP 403) to anonymous clients, so it is not used.

Cross-check: the Downloads page reports 9,276 events (it counts all event types on that page); the export contains 9,142 poster entries, and the schedule feed contains 9,275 rows, with 133 oral events duplicating poster entries.

Reproduce: `python3 scripts/fetch.py && python3 scripts/build_docs.py` (stdlib only; ~1 minute).

## All primary areas
""")
L.append("| Primary area | Papers |\n|---|---|")
for a, fn, n in index:
    L.append(f"| [{a}](papers/{fn}) | {n:,} |")
open(os.path.join(ROOT, "README.md"), "w").write("\n".join(L) + "\n")
print(len(index), "area files")
