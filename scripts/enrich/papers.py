"""Generate one-liner, plain summary, tags and paper type for every paper.

    PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --sample 200
    PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --dry-run
    PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --confirm
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
import sys
import time
from collections import defaultdict

import numpy as np

from . import config, llm, prompts
from .cache import Cache, digest
from .sentences import split_sentences
from .validate import validate_paper, validate_support
from .schema import PAPER_OUTPUT

HUB = ("Sydney", "Atlanta", "Paris")


def load_papers() -> list[dict]:
    return json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))


def hub_of(p: dict) -> str:
    s = p.get("poster_session") or ""
    return s.split()[0] if s else "none"


def abstract_hash(p: dict) -> str:
    return hashlib.sha256((" ".join(p["title"].split()) + "\x00" +
                          " ".join(p["abstract"].split())).encode()).hexdigest()


def load_sentences() -> dict:
    return json.loads(config.SENTENCES_JSON.read_text(encoding="utf8"))


def load_sentence_vectors():
    emb = np.load(config.SENTENCE_EMB)
    index = json.loads((config.ENRICHED / "sentence_index.json").read_text())
    return emb, index


def load_abstract_vectors():
    dedupe = json.loads((config.ENRICHED / "dedupe.json").read_text())
    aemb = np.load(config.ABSTRACT_EMB)
    return aemb, {int(k): int(v) for k, v in dedupe["id_to_unique"].items()}


def stratified(papers: list[dict], n: int, seed: int = 42) -> list[dict]:
    cells: dict[tuple, list[dict]] = defaultdict(list)
    for p in papers:
        cells[(p.get("track") or "unknown", p.get("presentation_type") or "unknown",
               "area" if p.get("primary_area") else "no-area", hub_of(p))].append(p)
    rng = random.Random(seed)
    queues = []
    for key in sorted(cells):
        rows = cells[key][:]
        rng.shuffle(rows)
        queues.append(rows)
    out = []
    while len(out) < min(n, len(papers)):
        progressed = False
        for q in queues:
            if q and len(out) < n:
                out.append(q.pop())
                progressed = True
        if not progressed:
            break
    out.sort(key=lambda p: p["id"])
    return out


def support_scores(obj, p, sentences, semb, sindex, aemb, id_to_u):
    """Cosine support for the one-liner and each summary sentence."""
    from .embed import encode

    texts = [obj["one_liner"]] + [s["text"] for s in obj["plain_summary"]]
    vecs = encode(texts, batch_size=8, max_length=128)
    a = aemb[id_to_u[p["id"]]]
    one = float(np.dot(vecs[0], a))
    off, count = sindex[str(p["id"])]
    src = semb[off:off + count].astype(np.float32)
    scores = []
    for item, v in zip(obj["plain_summary"], vecs[1:]):
        ss = [int(x) for x in item["sources"] if 0 <= int(x) < count]
        if not ss:
            scores.append(0.0)
        else:
            scores.append(float(np.max(src[ss] @ v)))
    return one, scores


def generate_one(p, sentences, support_ctx, cache: Cache, force: bool = False):
    key = digest(p["title"], p["abstract"], prompts.PAPER_PROMPT_VERSION,
                 config.model(), "schema-v1")
    if not force:
        hit = cache.get(key)
        if hit:
            # Textually identical rows (the Bridging-the-Future hub repeats) share
            # a cache key; the cached value carries the first row's id, so re-point it.
            value = dict(hit["value"])
            value["id"] = p["id"]
            value["abstract_sha256"] = abstract_hash(p)
            return value, {"cached": True, **{k: hit.get(k) for k in
                                              ("one_score", "summary_scores")}}
    user = prompts.paper_user(p["title"], sentences)
    errs: list[str] = []
    last_raw = None
    for attempt in range(4):
        obj, usage = llm.generate_json(prompts.PAPER_SYSTEM, user, PAPER_OUTPUT,
                                       temperature=0.0, max_tokens=800,
                                       timeout=150, retries=0)
        last_raw = obj
        errs = validate_paper(obj, sentences) + validate_support(obj, p["abstract"])
        one, scores = 0.0, []
        if not errs and support_ctx is not None:
            semb, sindex, aemb, id_to_u = support_ctx
            one, scores = support_scores(obj, p, sentences, semb, sindex, aemb, id_to_u)
            if one < 0.40:
                errs.append(f"one_liner support {one:.2f} < 0.40")
            if scores and min(scores) < 0.40:
                errs.append(f"summary support {min(scores):.2f} < 0.40")
        if not errs:
            value = {"id": p["id"], "abstract_sha256": abstract_hash(p), **obj,
                     "method": "llm", "model": config.model(),
                     "prompt_version": prompts.PAPER_PROMPT_VERSION}
            cache.put(key, value, one_score=round(one, 4),
                      summary_scores=[round(x, 4) for x in scores],
                      usage=usage, attempt=attempt)
            return value, {"cached": False, "usage": usage,
                           "one_score": one, "summary_scores": scores}
        user = prompts.paper_user(p["title"], sentences) + (
            "\nYour previous answer was rejected for: " + "; ".join(errs) +
            "\nReturn corrected JSON. Use only the numbering shown above. "
            "Do not add any number that is not in the abstract.")
    raise ValueError("; ".join(errs) + " | last=" + json.dumps(last_raw)[:400])


def write_jsonl(path, values: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as fh:
        for rec in sorted(values, key=lambda r: r["id"]):
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    tmp.replace(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-support-check", action="store_true")
    a = ap.parse_args()

    config.load_env()
    config.ensure_dirs()
    papers = load_papers()
    sentences = load_sentences()

    if a.ids:
        wanted = {int(x) for x in a.ids.split(",") if x.strip()}
        papers = [p for p in papers if p["id"] in wanted]
    elif a.sample:
        papers = stratified(papers, a.sample, a.seed)
    elif a.limit:
        papers = papers[: a.limit]

    sample_mode = bool(a.sample or a.limit or a.ids)
    out = (config.SAMPLE_DIR / "papers.jsonl") if sample_mode else config.PAPERS_JSONL
    if a.out:
        from pathlib import Path
        out = Path(a.out)

    cache = Cache("llm")
    pending = []
    cached_n = 0
    for p in papers:
        key = digest(p["title"], p["abstract"], prompts.PAPER_PROMPT_VERSION,
                     config.model(), "schema-v1")
        if not a.force and cache.get(key):
            cached_n += 1
        else:
            pending.append(p)

    # Token estimate.
    in_tok = sum((len(p["title"]) + len(p["abstract"])) / 3.6 + 260 for p in pending) + 300 * len(pending)
    out_tok = 240 * len(pending)
    print(f"selected {len(papers)}  cached {cached_n}  pending {len(pending)}")
    print(f"estimated tokens: input {in_tok/1e6:.2f}M  output {out_tok/1e6:.2f}M")
    if a.dry_run:
        tps = 30.0
        print(f"estimated wall clock at ~{tps:.0f} output tok/s: {out_tok/tps/3600:.1f}h "
              f"(plus prompt processing)")
        print("dry run: no model calls made")
        return
    if not sample_mode and not a.confirm:
        print("refusing a full run without --confirm (add --sample N for a sample, or --dry-run)")
        sys.exit(2)

    health = llm.health()
    print("backend:", health)
    if not health.get("ready"):
        print("model is not available; pull it first (ollama pull " + config.model() + ")")
        sys.exit(2)

    support_ctx = None
    if not a.no_support_check:
        support_ctx = (*load_sentence_vectors(), *load_abstract_vectors())
        # order: semb, sindex, aemb, id_to_u

    existing = {}
    if out.exists():
        for line in out.read_text(encoding="utf8").splitlines():
            if line.strip():
                rec = json.loads(line)
                existing[rec["id"]] = rec

    started = time.time()
    done = 0
    failures = []
    for p in papers:
        if p["id"] in existing:
            continue
        try:
            rec, info = generate_one(p, sentences[str(p["id"])], support_ctx, cache, a.force)
            existing[p["id"]] = rec
            done += 1
        except Exception as e:  # noqa: BLE001
            failures.append({"id": p["id"], "error": str(e)[:1500]})
            print(f"FAILED {p['id']}: {str(e)[:160]}")
        if done and done % 10 == 0:
            write_jsonl(out, list(existing.values()))
            rate = done / (time.time() - started)
            left = len(papers) - done - cached_n
            print(f"{done}/{len(pending)}  {rate*60:.1f}/min  eta {left/max(rate,1e-9)/60:.1f} min",
                  flush=True)
    write_jsonl(out, list(existing.values()))

    if failures:
        with config.FAILURES_JSONL.open("a", encoding="utf8") as fh:
            for f in failures:
                fh.write(json.dumps(f) + "\n")
        print(f"{len(failures)} failure(s) logged to {config.FAILURES_JSONL}")
    meta = json.loads(config.META_JSON.read_text()) if config.META_JSON.exists() else {}
    meta.setdefault("runs", []).append({
        "kind": "sample" if sample_mode else "full",
        "model": config.model(), "provider": config.provider(),
        "selected": len(papers), "cached": cached_n, "generated": done,
        "failed": len(failures), "output": str(out), "seconds": round(time.time() - started, 1),
    })
    config.META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf8")
    print(f"wrote {out} ({len(existing)} records)")


if __name__ == "__main__":
    main()
