"""Deterministic keyword labels for themes and topics (fallback for the LLM labels).

Labels come from distinctive title terms; descriptions are computed counts. No model,
no invented claims.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter

from . import config
from .extractive import build_idf, tokens

GENERIC = {"learning", "network", "networks", "neural", "model", "models", "data",
           "training", "inference", "efficient", "general", "analysis", "towards"}


def title_case(w: str) -> str:
    return "-".join(x.capitalize() for x in w.split("-"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms", type=int, default=2)
    a = ap.parse_args()
    config.ensure_dirs()
    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    by_id = {int(p["id"]): p for p in papers}
    clusters = json.loads(config.CLUSTERS_JSON.read_text(encoding="utf8"))
    idf = build_idf(papers)
    members: dict[str, list[int]] = {}
    for pid, info in clusters["papers"].items():
        members.setdefault(info["theme"], []).append(int(pid))
        members.setdefault(info["topic"], []).append(int(pid))

    def label_for(cid: str) -> tuple[str, str, list[str]]:
        ids = members.get(cid, [])
        tf = Counter()
        for pid in ids:
            tf.update(set(tokens(by_id[pid].get("title") or "")))
        score = {w: c * idf.get(w, 1.0) for w, c in tf.items()
                 if w not in GENERIC and not w.isdigit()}
        terms = [w for w, _ in sorted(score.items(), key=lambda kv: -kv[1])[: a.terms]]
        if not terms:
            terms = ["misc"]
        label = " & ".join(title_case(t) for t in terms)
        desc = f"{len(ids)} papers. Frequent title terms: " + ", ".join(terms) + "."
        return label, desc, terms

    seen = set()
    for obj in clusters["themes"] + clusters["topics"]:
        label, desc, terms = label_for(obj["id"])
        if label.lower() in seen:
            label = f"{label} ({obj['id']})"
        seen.add(label.lower())
        obj["label"] = label
        obj["description"] = desc
        obj["top_terms"] = terms
        obj["brief"] = ""
        obj["cites"] = []
    config.CLUSTERS_JSON.write_text(json.dumps(clusters, ensure_ascii=False), encoding="utf8")
    print(f"labelled {len(clusters['themes'])} themes and {len(clusters['topics'])} topics")


if __name__ == "__main__":
    main()
