#!/usr/bin/env python3
"""Join source metadata + enrichment and emit the site's data files.

Stdlib only. Works with partial enrichment (the site shows the abstract only
for papers that have not been generated yet).

Outputs
  site/src/data/papers.json        build-time join (Astro getStaticPaths)
  site/src/data/lookups.json       themes, topics, sessions, tracks, types
  site/src/data/stats.json         precomputed aggregates
  site/src/data/institutions.json  institution registry + counts
  site/public/data/index.json      slim client index (map/triage/search)
  site/public/data/search.json     author/institution/tag ids (lazy)
  site/public/data/shards/NN.json  paper detail shards
  site/public/data/manifest.json   id -> shard
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EN = DATA / "enriched"
SITE = ROOT / "site"

CITY_ZONE = {"Sydney": "Australia/Sydney", "Atlanta": "America/New_York",
             "Paris": "Europe/Paris"}
CORE = {"Main Track", "Datasets & Benchmarks", "Position Papers"}
TYPE_ORDER = ["Oral", "Spotlight", "Poster"]
SMALL = 30


def read_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf8"))
    return default


def read_jsonl(path: Path) -> dict[int, dict]:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[int(r["id"])] = r
    return out


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-") or "x"


def fix_url(u: str) -> str:
    """Author-entered project links sometimes omit the scheme."""
    u = (u or "").strip()
    if not u:
        return ""
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", u) or u.startswith("mailto:"):
        return u
    if u.startswith("//"):
        return "https:" + u
    return "https://" + u


def split_sentences(text: str) -> list[str]:
    """Same algorithm as the enrichment splitter, kept dependency-free."""
    text = (text or "").strip()
    if not text:
        return []
    text = re.sub(r"\s+", " ", text)
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\u0001", text)

    def repl(m):
        tok = m.group(1)
        if tok.lower() in {"e.g", "i.e", "et al", "fig", "figs", "eq", "eqs", "sec",
                           "vs", "approx", "dr", "prof", "st", "no", "al", "inc",
                           "ltd", "co", "corp", "ref", "refs", "tab", "etc", "u.s", "u.k"}:
            return tok + "\u0001"
        return m.group(0)

    protected = re.sub(r"([A-Za-z][A-Za-z.&'-]{0,12})\.(?=\s|$)", repl, protected)
    parts = re.split(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])", protected)
    out = []
    for p in parts:
        p = p.replace("\u0001", ".").strip()
        if p:
            out.append(p)
    return out or [text]


def venue_time(session: str, start: str) -> dict:
    if not session or not start:
        return {}
    city = session.split()[0]
    zone = CITY_ZONE.get(city)
    try:
        dt = datetime.fromisoformat(start)
    except ValueError:
        return {}
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    utc = dt.astimezone(timezone.utc)
    out = {"utc": utc.isoformat().replace("+00:00", "Z"), "city": city}
    if zone:
        loc = dt.astimezone(ZoneInfo(zone))
        out["local"] = loc.isoformat()
        out["zone"] = zone
        out["label"] = loc.strftime("%a %-d %b, %H:%M ") + (loc.tzname() or "")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-partial", action="store_true", default=True)
    ap.add_argument("--clean", action="store_true")
    args = ap.parse_args()

    papers = read_json(DATA / "papers.json", [])
    gen = read_jsonl(EN / "papers.jsonl")
    clusters = read_json(EN / "clusters.json", {"themes": [], "topics": [], "papers": {}})
    aff = read_json(EN / "affiliations.json", {"institutions": [], "by_raw": {}})
    sentences = read_json(EN / "sentences.json", {})

    if not papers:
        sys.exit("data/papers.json is missing")

    themes = clusters.get("themes", [])
    topics = clusters.get("topics", [])
    theme_by_id = {t["id"]: t for t in themes}
    topic_by_id = {t["id"]: t for t in topics}
    theme_i = {t["id"]: i for i, t in enumerate(themes)}
    topic_i = {t["id"]: i for i, t in enumerate(topics)}
    assign = clusters.get("papers", {})

    # ---- lookups -----------------------------------------------------------
    sessions = {}
    for p in papers:
        s = (p.get("poster_session") or "").strip()
        if not s or s in sessions:
            continue
        v = venue_time(s, p.get("poster_start") or "")
        sessions[s] = {
            "id": slug(s), "label": s, "city": v.get("city", ""),
            "start": p.get("poster_start") or "", "utc": v.get("utc", ""),
            "local": v.get("local", ""), "local_label": v.get("label", ""),
            "zone": v.get("zone", ""), "count": 0,
        }
    session_list = sorted(sessions.values(),
                          key=lambda x: (x["utc"] or "9999", x["city"], x["label"]))
    for i, s in enumerate(session_list):
        s["i"] = i
    session_i = {s["label"]: s["i"] for s in session_list}

    tracks = []
    for t in ["Main Track", "Datasets & Benchmarks", "Position Papers",
              "Journal-to-Conference Track", "Bridging the Future",
              "ML Reproducibility Challenge", ""]:
        if any((p.get("track") or "") == t for p in papers):
            tracks.append(t)
    track_i = {t: i for i, t in enumerate(tracks)}

    types = []
    for t in ["Oral", "Spotlight", "Poster", ""]:
        if any((p.get("presentation_type") or "") == t for p in papers):
            types.append(t)
    type_i = {t: i for i, t in enumerate(types)}

    sectors = ["academia", "industry", "mixed", "unknown"]
    sector_i = {s: i for i, s in enumerate(sectors)}
    paper_types = ["method", "benchmark_or_dataset", "theory", "application",
                   "position", "other", ""]

    inst_registry = aff.get("institutions", [])
    by_raw = aff.get("by_raw", {})
    canonical_ids = {x["canonical"]: i for i, x in enumerate(inst_registry)}

    # ---- join --------------------------------------------------------------
    rows = []
    theme_members = defaultdict(list)
    topic_members = defaultdict(list)
    for p in papers:
        pid = int(p["id"])
        g = gen.get(pid, {})
        c = assign.get(str(pid), {})
        sents = sentences.get(str(pid)) or split_sentences(p.get("abstract") or "")
        institutions = g.get("institutions")
        if not institutions:
            institutions = [{"raw": (a or "").strip(), "canonical": (a or "").strip(),
                             "type": "unknown", "country": "unknown"}
                            for a in p.get("affiliations", [])]
        session_label = (p.get("poster_session") or "").strip()
        sess = sessions.get(session_label)
        rec = {
            "id": pid,
            "title": p.get("title") or "",
            "authors": p.get("authors", []),
            "institutions": institutions,
            "abstract": p.get("abstract") or "",
            "sentences": sents,
            "track": p.get("track") or "",
            "type": p.get("presentation_type") or "",
            "decision": p.get("decision") or "",
            "area": p.get("primary_area") or "",
            "keywords": p.get("keywords") or "",
            "session": sess["label"] if sess else "",
            "session_id": sess["id"] if sess else "",
            "city": sess["city"] if sess else "",
            "start": sess["utc"] if sess else "",
            "start_local": sess["local"] if sess else "",
            "start_local_label": sess["local_label"] if sess else "",
            "oral_session": p.get("oral_session") or "",
            "one_liner": g.get("one_liner"),
            "plain_summary": g.get("plain_summary"),
            "tags": g.get("tags"),
            "paper_type": g.get("paper_type"),
            "generated": bool(g.get("one_liner")),
            "method": g.get("method") or ("llm" if g.get("model") else ""),
            "neighbours": g.get("neighbours") or [],
            "also_at": g.get("also_at") or [],
            "sector": g.get("sector") or "unknown",
            "theme": c.get("theme") or "",
            "topic": c.get("topic") or "",
            "x": c.get("x", 0.0),
            "y": c.get("y", 0.0),
            "links": {
                "neurips": fix_url(p.get("neurips_url") or ""),
                "openreview": fix_url(p.get("openreview_url") or ""),
                "pdf": fix_url(p.get("pdf_url") or ""),
                "oral": fix_url(p.get("oral_url") or ""),
                "project": fix_url(p.get("project_url") or ""),
            },
        }
        rows.append(rec)
        if rec["theme"]:
            theme_members[rec["theme"]].append(pid)
            topic_members[rec["topic"]].append(pid)
        if sess:
            sess["count"] += 1

    rows.sort(key=lambda r: r["id"])
    by_id = {r["id"]: r for r in rows}

    # ---- client index ------------------------------------------------------
    def i16(v):
        return max(-32767, min(32767, int(round(float(v or 0) * 32767))))

    index_rows = []
    for r in rows:
        index_rows.append([
            r["id"], r["title"], r["one_liner"] or "",
            i16(r["x"]), i16(r["y"]),
            theme_i.get(r["theme"], -1), topic_i.get(r["topic"], -1),
            track_i.get(r["track"], len(tracks) - 1 if "" in tracks else 0),
            type_i.get(r["type"], len(types) - 1 if "" in types else 0),
            session_i.get(r["session"], -1), sector_i.get(r["sector"], 3),
            paper_types.index(r["paper_type"]) if r["paper_type"] in paper_types else len(paper_types) - 1,
        ])
    index = {"v": 1, "count": len(rows), "papers": index_rows}

    # ---- search index ------------------------------------------------------
    authors = sorted({a for r in rows for a in r["authors"] if a})
    author_i = {a: i for i, a in enumerate(authors)}
    inst_names = sorted({i["canonical"] for r in rows for i in r["institutions"] if i["canonical"]})
    inst_i = {x: i for i, x in enumerate(inst_names)}
    tags = sorted({t for r in rows for t in (r["tags"] or []) if t})
    tag_i = {t: i for i, t in enumerate(tags)}
    search_rows = []
    for r in rows:
        search_rows.append([
            [author_i[a] for a in r["authors"] if a],
            sorted({inst_i[i["canonical"]] for i in r["institutions"] if i["canonical"]}),
            [tag_i[t] for t in (r["tags"] or []) if t],
        ])
    search = {"authors": authors, "institutions": inst_names, "tags": tags,
              "papers": search_rows}

    # ---- detail shards -----------------------------------------------------
    shard_size = 140
    shards = [rows[i:i + shard_size] for i in range(0, len(rows), shard_size)]
    shard_dir = SITE / "public" / "data" / "shards"
    if args.clean and shard_dir.exists():
        shutil.rmtree(shard_dir)
    shard_dir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for i, chunk in enumerate(shards):
        write = []
        for r in chunk:
            write.append({
                "id": r["id"], "sentences": r["sentences"],
                "plain_summary": r["plain_summary"], "tags": r["tags"],
                "paper_type": r["paper_type"], "institutions": r["institutions"],
                "neighbours": r["neighbours"], "links": r["links"],
                "session": r["session"], "city": r["city"], "start": r["start"],
                "theme": r["theme"], "topic": r["topic"],
            })
            manifest[str(r["id"])] = i
        (shard_dir / f"{i:02d}.json").write_text(
            json.dumps(write, ensure_ascii=False, separators=(",", ":")), encoding="utf8")

    # ---- stats -------------------------------------------------------------
    def counts(subset):
        c = Counter(r["type"] for r in subset)
        return {"count": len(subset), "oral": c["Oral"], "spotlight": c["Spotlight"],
                "poster": c["Poster"], "other": len(subset) - c["Oral"] - c["Spotlight"] - c["Poster"]}

    core_rows = [r for r in rows if r["track"] in CORE]

    def sel_block(key, label):
        groups = defaultdict(list)
        for r in rows:
            groups[r[key] or ""].append(r)
        out = []
        for g, rs in groups.items():
            if not g:
                continue
            c = counts(rs)
            core = [x for x in rs if x["track"] in CORE]
            cc = counts(core)
            selected = cc["oral"] + cc["spotlight"]
            out.append({"key": g, "label": label(rs),
                        **c, "core": cc["count"], "core_selected": selected,
                        "core_rate": (selected / cc["count"]) if cc["count"] else 0.0,
                        "small": cc["count"] < SMALL})
        out.sort(key=lambda x: -x["count"])
        return out

    def theme_label(rs):
        t = theme_by_id.get(rs[0]["theme"], {})
        return t.get("label") or rs[0]["theme"] or "Unassigned"

    def topic_label(rs):
        t = topic_by_id.get(rs[0]["topic"], {})
        return t.get("label") or rs[0]["topic"] or "Unassigned"

    stats = {
        "totals": {
            "papers": len(rows), "core": len(core_rows),
            "oral": sum(1 for r in rows if r["type"] == "Oral"),
            "spotlight": sum(1 for r in rows if r["type"] == "Spotlight"),
            "poster": sum(1 for r in rows if r["type"] == "Poster"),
            "generated": sum(1 for r in rows if r["generated"]),
            "themes": len(themes), "topics": len(topics),
            "cities": len({r["city"] for r in rows if r["city"]}),
            "institutions": len(inst_names),
        },
        "by_track": [], "by_type": [], "by_city": [], "by_theme": [],
        "by_area": [], "by_topic": [], "by_sector": [],
        "selective": {"by_theme": [], "by_topic": [], "by_area": []},
    }

    def simple(key, name=lambda x: x or "Not listed"):
        out = []
        groups = defaultdict(list)
        for r in rows:
            groups[r[key] or ""].append(r)
        for g, rs in groups.items():
            c = counts(rs)
            out.append({"key": g, "label": name(g), **c})
        out.sort(key=lambda x: -x["count"])
        return out

    stats["by_track"] = simple("track")
    stats["by_type"] = simple("type")
    stats["by_city"] = simple("city")
    stats["by_sector"] = simple("sector")
    stats["by_theme"] = sel_block("theme", theme_label)
    stats["by_topic"] = sel_block("topic", topic_label)
    stats["by_area"] = sel_block("area", lambda rs: rs[0]["area"] or "Not listed")
    stats["selective"]["by_theme"] = stats["by_theme"]
    stats["selective"]["by_topic"] = stats["by_topic"]
    stats["selective"]["by_area"] = stats["by_area"]

    # ---- institutions ------------------------------------------------------
    inst_stats = []
    theme_counts = defaultdict(Counter)
    inst_to_papers = defaultdict(list)
    for r in rows:
        for cname in {i.get("canonical") for i in r["institutions"] if i.get("canonical")}:
            inst_to_papers[cname].append(r)
            theme_counts[cname][r["theme"] or ""] += 1
    for reg in inst_registry:
        cname = reg["canonical"]
        rs = inst_to_papers.get(cname, [])
        if not rs:
            continue
        c = counts(rs)
        top = theme_counts[cname].most_common(1)
        top_theme = top[0][0] if top else ""
        inst_stats.append({
            "id": reg.get("id"), "slug": reg.get("slug", slug(cname)),
            "canonical": cname, "type": reg.get("type", "unknown"),
            "country": reg.get("country", "unknown"),
            "variants": reg.get("variants", []),
            "papers": c["count"], "oral": c["oral"], "spotlight": c["spotlight"],
            "poster": c["poster"], "top_theme": top_theme,
            "top_theme_label": (theme_by_id.get(top_theme, {}) or {}).get("label", top_theme),
        })
    inst_stats.sort(key=lambda x: (-x["papers"], x["canonical"]))
    for i, x in enumerate(inst_stats):
        x["rank"] = i + 1

    # ---- theme/topic pages -------------------------------------------------
    def enrich_cluster(obj, kind):
        members = (theme_members if kind == "theme" else topic_members).get(obj["id"], [])
        rs = [by_id[i] for i in members if i in by_id]
        c = counts(rs)
        top_inst = Counter()
        for r in rs:
            for name in {i["canonical"] for i in r["institutions"] if i["canonical"]}:
                top_inst[name] += 1
        return {
            "id": obj["id"], "slug": slug(obj["label"]) + "-" + obj["id"] if obj.get("label")
            else obj["id"],
            "label": obj.get("label") or obj["id"],
            "description": obj.get("description") or "",
            "brief": obj.get("brief") or "",
            "cites": obj.get("cites") or [],
            "top_terms": obj.get("top_terms") or [],
            "color": obj.get("color", ""),
            "center": obj.get("center", [0, 0]),
            "theme": obj.get("theme", ""),
            "count": c["count"], "oral": c["oral"], "spotlight": c["spotlight"],
            "poster": c["poster"],
            "share": (c["oral"] + c["spotlight"]) / c["count"] if c["count"] else 0.0,
            "top_institutions": [[k, v] for k, v in top_inst.most_common(10)],
        }

    theme_pages = [enrich_cluster(t, "theme") for t in themes]
    topic_pages = [enrich_cluster(t, "topic") for t in topics]
    for t in theme_pages:
        t["topics"] = [x["id"] for x in topic_pages if x["theme"] == t["id"]]

    lookups = {
        "themes": theme_pages, "topics": topic_pages,
        "sessions": session_list,
        "tracks": tracks, "types": types, "sectors": sectors,
        "paper_types": paper_types,
        "cities": sorted({s["city"] for s in session_list if s["city"]}),
    }

    # ---- write -------------------------------------------------------------
    out_src = SITE / "src" / "data"
    out_src.mkdir(parents=True, exist_ok=True)
    out_pub = SITE / "public" / "data"
    out_pub.mkdir(parents=True, exist_ok=True)

    def dump(path, obj, pretty=False):
        path.write_text(json.dumps(obj, ensure_ascii=False,
                                   indent=1 if pretty else None,
                                   separators=None if pretty else (",", ":")),
                        encoding="utf8")

    dump(out_src / "papers.json", rows)
    dump(out_src / "lookups.json", lookups)
    dump(out_src / "stats.json", stats)
    dump(out_src / "institutions.json", inst_stats)
    dump(out_pub / "index.json", index)
    dump(out_pub / "search.json", search)
    dump(out_pub / "lookups.json", lookups)
    dump(out_pub / "institutions.json", inst_stats)
    dump(out_pub / "manifest.json", {"v": 1, "size": shard_size,
                                      "shards": len(shards), "ids": manifest})

    # Static scatter for the home page (no 1 MB client payload on first load).
    W, H, pad = 900, 520, 18
    theme_color = {t["id"]: (t.get("color") or "#8a93a3") for t in themes}
    bits = []
    for r in rows:
        cx = (float(r["x"] or 0) + 1) / 2 * (W - 2 * pad) + pad
        cy = (1 - (float(r["y"] or 0) + 1) / 2) * (H - 2 * pad) + pad
        bits.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.1" fill="{theme_color.get(r["theme"], "#9aa3b2")}"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-label="Scatter of {len(rows)} NeurIPS papers by topic">'
           f'<rect width="{W}" height="{H}" fill="transparent"/>' + "".join(bits) + '</svg>')
    (out_pub / "hero.svg").write_text(svg, encoding="utf8")

    print(f"papers {len(rows)}  generated {stats['totals']['generated']}  "
          f"themes {len(themes)}  topics {len(topics)}  institutions {len(inst_stats)}")
    print(f"index {len(index_rows)} rows; search authors {len(authors)} "
          f"institutions {len(inst_names)} tags {len(tags)}; shards {len(shards)}")
    for p in [out_pub / "index.json", out_pub / "search.json"]:
        print(f"  {p.relative_to(SITE)}: {p.stat().st_size/1e6:.2f} MB raw")


if __name__ == "__main__":
    main()
