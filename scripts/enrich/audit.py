"""Build a hand-check worksheet for the generated sample, plus automated stats."""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

from . import config
from .sentences import split_sentences


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip()]


def cache_scores() -> dict[int, dict]:
    out: dict[int, dict] = {}
    for p in (config.CACHE / "llm").rglob("*.json"):
        try:
            obj = json.loads(p.read_text(encoding="utf8"))
        except Exception:
            continue
        v = obj.get("value") or {}
        pid = v.get("id")
        if pid:
            out[int(pid)] = {"one": obj.get("one_score"),
                             "summary": obj.get("summary_scores") or [],
                             "usage": obj.get("usage") or {}}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", default=str(config.SAMPLE_DIR / "papers.jsonl"))
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--out", default=str(config.ENRICHED / "audit_worksheet.md"))
    a = ap.parse_args()
    config.ensure_dirs()

    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    by_id = {int(p["id"]): p for p in papers}
    rows = read_jsonl(Path(a.sample))
    if not rows:
        rows = read_jsonl(config.PAPERS_JSONL)
    if not rows:
        raise SystemExit("no sample output yet; run enrich.papers --sample 200")

    scores = cache_scores()
    gen = [r for r in rows if r.get("one_liner")]
    print(f"sample rows {len(rows)}  generated {len(gen)}  failed {len(rows)-len(gen)}")

    types = Counter(r.get("paper_type") for r in gen)
    one_words = [len((r.get("one_liner") or "").split()) for r in gen]
    summ_counts = [len(r.get("plain_summary") or []) for r in gen]
    tag_counts = [len(r.get("tags") or []) for r in gen]
    support = [scores[r["id"]]["one"] for r in gen if r["id"] in scores and scores[r["id"]]["one"] is not None]
    ssum = [x for r in gen if r["id"] in scores for x in (scores[r["id"]]["summary"] or [])]
    print(f"paper types {dict(types)}")
    print(f"one-liner words median {statistics.median(one_words) if one_words else 0} max {max(one_words) if one_words else 0}")
    print(f"summaries median {statistics.median(summ_counts) if summ_counts else 0}; tags median {statistics.median(tag_counts) if tag_counts else 0}")
    if support:
        print(f"one-liner support min {min(support):.2f} median {statistics.median(support):.2f}")
    if ssum:
        print(f"summary support min {min(ssum):.2f} median {statistics.median(ssum):.2f}")

    # Pick a spread: lowest support first, then stratified by track/type.
    ranked = sorted(gen, key=lambda r: (scores.get(r["id"], {}).get("one") or 9))
    picked = ranked[:6]
    seen = {r["id"] for r in picked}
    cells: dict[tuple, list[dict]] = {}
    for r in gen:
        p = by_id[r["id"]]
        cells.setdefault((p.get("track") or "", p.get("presentation_type") or ""), []).append(r)
    for key in sorted(cells):
        for r in cells[key]:
            if r["id"] not in seen:
                picked.append(r); seen.add(r["id"]); break
        if len(picked) >= a.n:
            break
    for r in gen:
        if len(picked) >= a.n:
            break
        if r["id"] not in seen:
            picked.append(r); seen.add(r["id"])
    picked = picked[: a.n]

    L = ["# Enrichment audit worksheet", "",
         f"Sample: {len(rows)} papers; generated {len(gen)}. Hand-check the {len(picked)} below.", ""]
    for r in picked:
        p = by_id[r["id"]]
        sents = split_sentences(p["abstract"])
        sc = scores.get(r["id"], {})
        L += [f"## {p['id']} — {p['title']}", "",
              f"- Track: {p.get('track') or '(blank)'} · Type: {p.get('presentation_type') or '(blank)'} · Area: {p.get('primary_area') or '(blank)'}",
              f"- Support: one-liner {sc.get('one')} · summary {sc.get('summary')}",
              "", "**Abstract sentences**", ""]
        for i, s in enumerate(sents):
            L.append(f"{i}. {s}")
        L += ["", "**One-liner**", "", r.get("one_liner") or "(none)", "", "**Plain summary**", ""]
        for x in r.get("plain_summary") or []:
            L.append(f"- {x['text']}  `sources={x['sources']}`")
        L += ["", f"**Tags**: {', '.join(r.get('tags') or [])}", "",
              f"**Type**: {r.get('paper_type')}", "",
              "**Check**: [ ] no new number/fact · [ ] summary matches cited sentences · [ ] type sensible · [ ] tags specific · [ ] affiliation spot-check", "",
              "---", ""]
    Path(a.out).write_text("\n".join(L), encoding="utf8")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
