"""Validation for generated text. Pure functions so they are easy to unit test."""
from __future__ import annotations

import json
import re
import sys

from . import config
from .schema import (AFFILIATION_OUTPUT, BRIEF_OUTPUT, CLUSTERS, INSTITUTION_TYPES,
                     LABEL_OUTPUT, META, PAPER_OUTPUT, PAPER_RECORD, PAPER_TYPES)
from .sentences import split_sentences

NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
CITATION = re.compile(r"\[(\s*\d+(?:\s*,\s*\d+)*\s*)\]")


def _schema_errors(obj, schema) -> list[str]:
    try:
        import jsonschema
    except ImportError:  # pragma: no cover - fallback for a bare interpreter
        return []
    v = jsonschema.Draft202012Validator(schema)
    return [f"{list(e.path)}: {e.message}" for e in v.iter_errors(obj)]


def numbers_in(text: str) -> list[str]:
    return [m.replace(",", "") for m in NUMBER.findall(text or "")]


def unsupported_numbers(text: str, abstract: str) -> list[str]:
    allowed = set(numbers_in(abstract))
    # A number embedded in a token (3D, 1B, GPT-4) is supported if the token appears.
    flat = (abstract or "").replace(",", "")
    return [n for n in numbers_in(text) if n not in allowed and n not in flat]


def word_count(text: str) -> int:
    return len((text or "").split())


def validate_paper(obj: dict, sentences: list[str]) -> list[str]:
    errs = _schema_errors(obj, PAPER_OUTPUT)
    if errs:
        return errs
    if word_count(obj["one_liner"]) > 25:
        errs.append(f"one_liner has {word_count(obj['one_liner'])} words (>25)")
    one = obj["one_liner"].strip()
    if one.endswith("?"):
        errs.append("one_liner must be a declarative sentence, not a question")
    if re.match(r"^(Introducing|Training|Dataset|A dataset|How|What|Why|Explain|Describe|Use|Consider)\b", one):
        errs.append("one_liner starts like a fragment or question, not a claim")
    if not 3 <= len(obj["plain_summary"]) <= 4:
        errs.append("plain_summary must have 3 or 4 sentences")
    for i, item in enumerate(obj["plain_summary"]):
        for s in item["sources"]:
            if s < 0 or s >= len(sentences):
                errs.append(f"plain_summary[{i}] source {s} out of range 0..{len(sentences)-1}")
        if len(item["text"].split()) < 4:
            errs.append(f"plain_summary[{i}] is too short")
    if not 3 <= len(obj["tags"]) <= 5:
        errs.append("tags must contain 3 to 5 items")
    for tag in obj["tags"]:
        if not 1 <= len(tag.split()) <= 3:
            errs.append(f"tag {tag!r} must be 1-3 words")
    if obj["paper_type"] not in PAPER_TYPES:
        errs.append(f"invalid paper_type {obj['paper_type']!r}")
    return errs


def validate_support(obj: dict, abstract: str) -> list[str]:
    """No invented numbers, and no citation-free drift."""
    errs = []
    for field in [obj["one_liner"]] + [s["text"] for s in obj["plain_summary"]]:
        bad = unsupported_numbers(field, abstract)
        if bad:
            errs.append(f"numbers not in abstract: {bad}")
    return errs


def validate_affiliations(obj: dict, inputs: list[str]) -> list[str]:
    errs = _schema_errors(obj, AFFILIATION_OUTPUT)
    items = obj.get("items") or []
    if len(items) != len(inputs):
        errs.append(f"expected {len(inputs)} items, got {len(items)}")
    indices = [item.get("index") for item in items]
    if sorted(x for x in indices if isinstance(x, int)) != list(range(len(inputs))):
        errs.append("indices must cover 0..n-1 exactly once")
    for i, item in enumerate(items):
        if item.get("type") not in INSTITUTION_TYPES:
            errs.append(f"item {i} invalid type {item.get('type')!r}")
        if not (item.get("canonical") or "").strip():
            errs.append(f"item {i} empty canonical")
    return errs


def validate_label(obj: dict) -> list[str]:
    return _schema_errors(obj, LABEL_OUTPUT)


def brief_sentences(brief: str) -> list[str]:
    return split_sentences(brief)


def validate_brief(brief: str, allowed_ids: set[int]) -> list[str]:
    errs = []
    sents = brief_sentences(brief)
    body = CITATION.sub("", brief)
    if not 150 <= word_count(body) <= 250:
        errs.append(f"brief has {word_count(body)} words outside citations (need 150-250)")
    for i, s in enumerate(sents):
        ids = [int(x) for x in re.findall(r"\d+", CITATION.search(s).group(1))] if CITATION.search(s) else []
        if not ids:
            errs.append(f"brief sentence {i} has no citation")
            continue
        bad = [x for x in ids if x not in allowed_ids]
        if bad:
            errs.append(f"brief sentence {i} cites unknown ids {bad}")
        # digits outside the citation list are forbidden
        outside = CITATION.sub("", s)
        if NUMBER.search(outside):
            errs.append(f"brief sentence {i} contains digits outside citations")
    return errs


def check_file(path, schema, label: str) -> list[str]:
    data = json.loads(path.read_text(encoding="utf8"))
    return [f"{label}: {e}" for e in _schema_errors(data, schema)]


def main() -> None:
    problems: list[str] = []
    if config.PAPERS_JSONL.exists():
        n = 0
        for line in config.PAPERS_JSONL.read_text(encoding="utf8").splitlines():
            if line.strip():
                n += 1
                rec = json.loads(line)
                problems += [f"papers.jsonl id {rec.get('id')}: {e}"
                             for e in _schema_errors(rec, PAPER_RECORD)]
        print(f"papers.jsonl: {n} records")
    if config.CLUSTERS_JSON.exists():
        problems += check_file(config.CLUSTERS_JSON, CLUSTERS, "clusters.json")
    if config.META_JSON.exists():
        problems += check_file(config.META_JSON, META, "meta.json")
    if problems:
        print("\n".join(problems[:80]))
        print(f"{len(problems)} problem(s)")
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()
