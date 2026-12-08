"""Join generated text, affiliations, neighbours and duplicate groups into one JSONL."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter

from . import config
from .affiliations import norm


def refine_type(p: dict, t: str | None) -> str | None:
    """Use the official track as a prior; the model is unreliable on position/repro types."""
    track = p.get("track") or ""
    abstract = p.get("abstract") or ""
    title = p.get("title") or ""
    if track == "Position Papers":
        return "position"
    if track == "Datasets & Benchmarks":
        return "benchmark_or_dataset"
    if track == "ML Reproducibility Challenge":
        return "other"
    if t == "application" and re.search(
            r"\bwe\s+(introduce|propose|develop|present)\b[^.]{0,90}"
            r"\b(framework|method|algorithm|approach|objective|pipeline)\b", abstract, re.I):
        return "method"
    if t in (None, "other", "application") and re.search(
            r"\b(dataset|benchmark)\b", title, re.I):
        return "benchmark_or_dataset"
    return t


def read_jsonl(path) -> dict[int, dict]:
    out = {}
    if path and path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                rec = json.loads(line)
                out[int(rec["id"])] = rec
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample-only", action="store_true")
    a = ap.parse_args()
    config.ensure_dirs()

    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    def is_llm(v: dict) -> bool:
        return bool(v.get("one_liner")) and (v.get("method") == "llm" or bool(v.get("model")))

    gen = {}
    if not a.sample_only:
        gen.update({k: v for k, v in read_jsonl(config.PAPERS_JSONL).items() if is_llm(v)})
    gen.update({k: v for k, v in read_jsonl(config.SAMPLE_DIR / "papers.jsonl").items()
                if is_llm(v)})
    ext = read_jsonl(config.ENRICHED / "extractive.jsonl")

    aff = {}
    if config.AFFILIATIONS_JSON.exists():
        aff = json.loads(config.AFFILIATIONS_JSON.read_text(encoding="utf8"))
    by_raw = aff.get("by_raw", {})
    nbrs = {}
    if (config.ENRICHED / "neighbours.json").exists():
        nbrs = json.loads((config.ENRICHED / "neighbours.json").read_text())
    dedupe = {}
    if (config.ENRICHED / "dedupe.json").exists():
        dedupe = json.loads((config.ENRICHED / "dedupe.json").read_text())
    group_of = {int(k): int(v) for k, v in dedupe.get("id_to_unique", {}).items()}
    groups: dict[int, list[int]] = {}
    for uid in set(group_of.values()):
        groups[uid] = [pid for pid, u in group_of.items() if u == uid]

    rows = []
    for p in papers:
        g = gen.get(p["id"]) or ext.get(p["id"]) or {}
        raw_method = g.get("method") or ("llm" if g.get("model") else "")
        method = ("llm" if raw_method == "llm"
                  else "extractive" if str(raw_method).startswith("extractive")
                  else raw_method)
        institutions = []
        types = []
        for raw in p["affiliations"]:
            raw = (raw or "").strip()
            if not raw:
                institutions.append({"raw": "", "canonical": "", "type": "unknown", "country": ""})
                continue
            hit = by_raw.get(norm(raw)) or {}
            inst = {"raw": raw,
                    "canonical": hit.get("canonical", raw),
                    "type": hit.get("type", "unknown"),
                    "country": hit.get("country", "unknown")}
            institutions.append(inst)
            if inst["type"] in ("academia", "industry"):
                types.append(inst["type"])
        if "academia" in types and "industry" in types:
            sector = "mixed"
        elif types:
            sector = Counter(types).most_common(1)[0][0]
        else:
            sector = "unknown"
        uid = group_of.get(p["id"])
        also = [x for x in groups.get(uid, []) if x != p["id"]] if uid is not None else []
        rows.append({
            "id": p["id"],
            "abstract_sha256": hashlib.sha256(
                (" ".join(p["title"].split()) + "\x00" +
                 " ".join(p["abstract"].split())).encode()).hexdigest(),
            "generated": bool(g.get("one_liner")),
            "method": method,
            "one_liner": g.get("one_liner"),
            "plain_summary": g.get("plain_summary"),
            "tags": g.get("tags"),
            "paper_type": refine_type(p, g.get("paper_type")),
            "model": g.get("model"),
            "prompt_version": g.get("prompt_version"),
            "institutions": institutions,
            "sector": sector,
            "neighbours": nbrs.get(str(p["id"]), []),
            "also_at": also,
        })
    tmp = config.PAPERS_JSONL.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as fh:
        for rec in rows:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    tmp.replace(config.PAPERS_JSONL)
    print(f"wrote {config.PAPERS_JSONL}: {len(rows)} records, "
          f"{sum(1 for r in rows if r['generated'])} with generated text")


if __name__ == "__main__":
    main()
