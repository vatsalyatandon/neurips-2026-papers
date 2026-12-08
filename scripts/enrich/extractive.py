"""Deterministic extractive fallback for papers without LLM output.

Every sentence is copied verbatim from the abstract. No model is involved, so
there is nothing invented. The site labels these "Extractive from the abstract",
separately from the LLM-generated sample.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict

from . import config
from .sentences import split_sentences

STOP = set("""a an the and or but if while of to in on for with by from as at is are was were be been
being this that these those we our you your they their it its can could may might will would should
not no more most such than then there here which who whom whose what when where why how also into over
under between among during before after above below up down out off again further once only own same so
too very paper papers work works approach approaches method methods result results show shows using use
used based new novel propose proposed present presents introduce introduces provide provides
""".split())
WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9-]{2,24}")


def stem(w: str) -> str:
    for suf in ("ations", "ation", "ments", "ment", "ings", "ing", "ies", "es", "s"):
        if len(w) > len(suf) + 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text: str) -> list[str]:
    text = re.sub(r"\$[^$]*\$", " ", text or "")
    text = re.sub(r"\\[a-zA-Z]+", " ", text)
    out = []
    for w in WORD.findall(text.lower()):
        if w in STOP or len(w) < 3:
            continue
        out.append(stem(w))
    return out


def rank_sentences(sents: list[str]) -> list[float]:
    n = len(sents)
    if n <= 1:
        return [1.0] * n
    toks = [tokens(s) for s in sents]
    df = Counter(w for ts in toks for w in set(ts))
    vecs = []
    for ts in toks:
        tf = Counter(ts)
        vecs.append({w: (1 + math.log(c)) * math.log((n + 1) / (1 + df[w])) for w, c in tf.items()})
    def cos(a, b):
        if not a or not b:
            return 0.0
        dot = sum(v * b.get(k, 0) for k, v in a.items())
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return dot / (na * nb + 1e-9)
    sim = [[cos(vecs[i], vecs[j]) if i != j else 0.0 for j in range(n)] for i in range(n)]
    row = [sum(x) for x in sim]
    p = [1.0 / n] * n
    for _ in range(40):
        new = [0.15 / n] * n
        for j in range(n):
            if row[j] <= 0:
                continue
            for i in range(n):
                if sim[j][i]:
                    new[i] += 0.85 * p[j] * sim[j][i] / row[j]
        p = new
    return p


def trim_to_words(s: str, limit: int = 25) -> str:
    words = s.split()
    if len(words) <= limit:
        return s
    # Prefer a clause boundary inside the limit.
    prefix = " ".join(words[:limit])
    for sep in (", ", "; ", ": "):
        idx = prefix.rfind(sep)
        if idx > len(prefix) * 0.45:
            return prefix[:idx].strip() + " …"
    return prefix.rstrip(" ,;:") + " …"


def make_one_liner(sents: list[str], scores: list[float]) -> tuple[str, int]:
    order = sorted(range(len(sents)), key=lambda i: -scores[i])
    for i in order:
        s = sents[i].strip()
        if not s or s.endswith("?"):
            continue
        return trim_to_words(s, 18), i
    return trim_to_words(sents[0], 18), 0


def make_summary(sents: list[str], scores: list[float], keep: int = 4) -> list[dict]:
    if len(sents) <= 3:
        idx = list(range(len(sents)))
    else:
        top = sorted(range(len(sents)), key=lambda i: -scores[i])[:keep]
        idx = sorted(top)
    return [{"text": sents[i], "sources": [i]} for i in idx]


def guess_type(p: dict) -> str:
    track = p.get("track") or ""
    title = p.get("title") or ""
    text = title + ". " + (p.get("abstract") or "")
    if track == "Position Papers":
        return "position"
    if track in ("Datasets & Benchmarks",):
        return "benchmark_or_dataset"
    if track == "ML Reproducibility Challenge":
        return "other"
    if re.search(r"\b(dataset|benchmark)\b", title, re.I) or re.search(
            r"\b(we|this paper)\s+(introduce|present|release|construct|build)\b[^.]{0,120}"
            r"\b(dataset|benchmark)\b", text, re.I):
        return "benchmark_or_dataset"
    if re.search(r"\b(we prove|theorem|lemma|asymptotic|upper bound|lower bound|guarantee)\b", text, re.I):
        return "theory"
    if re.search(r"\b(we propose|we introduce|we develop|framework|algorithm|architecture|pipeline)\b", text, re.I):
        return "method"
    if re.search(r"\b(we apply|application|clinical|patients|robot|robotics|health)\b", text, re.I):
        return "application"
    return "other"


def build_idf(papers: list[dict]) -> dict[str, float]:
    df = Counter()
    for p in papers:
        seen = set(tokens((p.get("title") or "") + " " + (p.get("abstract") or "")))
        df.update(seen)
    n = max(1, len(papers))
    return {w: math.log((n + 1) / (1 + c)) for w, c in df.items()}


def make_tags(p: dict, idf: dict[str, float], k: int = 4) -> list[str]:
    title_tf = Counter(tokens(p.get("title") or ""))
    body_tf = Counter(tokens(p.get("abstract") or ""))
    score = {}
    for w in set(title_tf) | set(body_tf):
        if w in STOP or len(w) < 3:
            continue
        score[w] = (3 * title_tf.get(w, 0) + body_tf.get(w, 0)) * idf.get(w, 1.0)
    words = [w for w, _ in sorted(score.items(), key=lambda kv: -kv[1])[:k]]
    return words


def sha(p: dict) -> str:
    return hashlib.sha256((" ".join(p["title"].split()) + "\x00" +
                           " ".join(p["abstract"].split())).encode()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    config.ensure_dirs()
    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    gen = {}
    if config.PAPERS_JSONL.exists():
        for line in config.PAPERS_JSONL.read_text(encoding="utf8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("one_liner"):
                    gen[int(r["id"])] = r

    print("computing idf…")
    idf = build_idf(papers)
    out = []
    for p in papers:
        if p["id"] in gen and not a.force:
            continue
        sents = split_sentences(p.get("abstract") or "")
        if not sents:
            continue
        scores = rank_sentences(sents)
        one, source = make_one_liner(sents, scores)
        summary = make_summary(sents, scores, keep=4)
        # Ensure the one-liner's sentence is represented in the summary.
        if not any(source in x["sources"] for x in summary):
            summary = sorted(summary + [{"text": sents[source], "sources": [source]}],
                             key=lambda x: x["sources"][0])[:4]
        out.append({
            "id": p["id"], "abstract_sha256": sha(p),
            "one_liner": one, "plain_summary": summary,
            "tags": make_tags(p, idf, k=3)[:3], "paper_type": guess_type(p),
            "method": "extractive-textrank-v1", "model": None,
        })
    path = config.ENRICHED / "extractive.jsonl"
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as fh:
        for r in sorted(out, key=lambda x: x["id"]):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)
    print(f"wrote {path}: {len(out)} extractive records")


if __name__ == "__main__":
    main()
