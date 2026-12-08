"""Canonicalise 6,948 free-text affiliation strings.

Rules + curated alias table first; a local LLM for the long tail. "unknown" is an
acceptable country/type. Raw strings are always preserved.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict

from . import config, llm, prompts
from .cache import Cache, digest
from .schema import AFFILIATION_OUTPUT, INSTITUTION_TYPES
from .validate import validate_affiliations

ALIASES = json.loads((config.PKG / "alias_table.json").read_text(encoding="utf8"))


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"\s+", " ", s).strip().strip(";,")
    return s


def key(s: str) -> str:
    return norm(s).lower()


def first_institution(s: str) -> str:
    """Take the first of a multi-institution string, without splitting city commas."""
    for sep in (" | ", " |", "| ", ";", " / ", " /"):
        if sep in s:
            s = s.split(sep)[0]
    return s.strip()


def guess_type(s: str) -> str:
    t = s.lower()
    if any(w in t for w in ("university", "université", "universitat", "universität",
                            "college", "school", "institute of technology", "academy",
                            "polytechnic", "ecole", "école", "faculty")):
        return "academia"
    if any(w in t for w in (" inc", " ltd", " corp", " llc", " gmbh", "technologies",
                            " labs", " laboratory", " research", " company", " co.")):
        return "industry"
    if any(w in t for w in ("ministry", "agency", "government", "national laboratory")):
        return "government"
    if any(w in t for w in ("foundation", "trust", "non-profit", "nonprofit")):
        return "non-profit"
    return "unknown"


def rule_lookup(raw: str) -> dict | None:
    k = key(first_institution(raw))
    if k in ALIASES["aliases"]:
        return dict(ALIASES["aliases"][k])
    # exact alias of the whole string (some entries intentionally include commas)
    k2 = key(raw)
    if k2 in ALIASES["aliases"]:
        return dict(ALIASES["aliases"][k2])
    return None


def fallback(raw: str) -> dict:
    s = first_institution(norm(raw))
    return {"canonical": s, "type": guess_type(s), "country": "unknown"}


def llm_batch(items: list[str], cache: Cache) -> dict[str, dict]:
    k = digest("\n".join(items), prompts.AFFIL_PROMPT_VERSION, config.model())
    hit = cache.get(k)
    if hit:
        return hit["value"]
    user = prompts.affil_user(items)
    errs: list[str] = []
    for attempt in range(2):
        obj, usage = llm.generate_json(prompts.AFFIL_SYSTEM, user, AFFILIATION_OUTPUT,
                                       temperature=0.0, max_tokens=2000)
        errs = validate_affiliations(obj, items)
        if not errs:
            break
        user = prompts.affil_user(items) + (
            "\nYour previous answer was rejected: " + "; ".join(errs[:4]) +
            "\nReturn exactly one object per input, with index 0..n-1.")
    if errs:
        raise ValueError("; ".join(errs[:6]))
    out = {}
    for item in obj["items"]:
        raw = items[int(item["index"])]
        out[raw] = {"canonical": norm(item["canonical"]),
                    "type": item["type"] if item["type"] in INSTITUTION_TYPES else "unknown",
                    "country": norm(item["country"]) or "unknown"}
    cache.put(k, out, usage=usage)
    return out


def fixed_canonical(name: str) -> str:
    name = norm(name)
    fix = ALIASES["canonical_fix"]
    return fix.get(name.lower(), name)


def fixed_country(country: str) -> str:
    c = norm(country)
    if not c or c.lower() in ("unknown", "n/a", "na"):
        return "unknown"
    return ALIASES["country_fix"].get(c.lower(), c)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "institution"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--rules-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=40)
    ap.add_argument("--min-freq", type=int, default=1,
                    help="below this raw-string frequency, use rules instead of the model")
    a = ap.parse_args()
    config.load_env()
    config.ensure_dirs()

    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    freq = Counter()
    for p in papers:
        for raw in p["affiliations"]:
            if raw and raw.strip():
                freq[norm(raw)] += 1

    resolved: dict[str, dict] = {}
    pending: list[tuple[str, int]] = []
    for raw, n in freq.items():
        hit = rule_lookup(raw)
        if hit:
            resolved[raw] = hit
        else:
            pending.append((raw, n))
    pending.sort(key=lambda kv: (-kv[1], kv[0]))
    alias_n = len(resolved)
    if a.min_freq > 1:
        keep = []
        for raw, n in pending:
            if n < a.min_freq:
                resolved[raw] = fallback(raw)
            else:
                keep.append((raw, n))
        pending = keep
    if a.limit:
        pending = pending[: a.limit]

    print(f"distinct affiliations {len(freq)}  alias/rule {len(resolved)}  llm pending {len(pending)}")
    est_in = sum((len(r) / 3.6 + 40) for r, _ in pending) + len(pending) * 20
    print(f"estimated tokens: input {est_in/1e6:.2f}M  output {len(pending)*25/1e6:.2f}M")
    if a.dry_run:
        print("dry run: no model calls made")
        return
    if not a.rules_only and pending and not a.confirm and not a.limit:
        print("refusing the full affiliation pass without --confirm (or use --limit/--dry-run)")
        sys.exit(2)

    cache = Cache("affil")
    started = time.time()
    rules_n = 0
    if a.rules_only:
        rules_n = len(pending)
        for raw, _ in pending:
            resolved[raw] = fallback(raw)
        pending = []
    else:
        health = llm.health()
        print("backend:", health)
        if not health.get("ready"):
            print("model not available; rerun with --rules-only or pull the model")
            sys.exit(2)
        for i in range(0, len(pending), a.batch):
            chunk = [r for r, _ in pending[i : i + a.batch]]
            try:
                got = llm_batch(chunk, cache)
            except Exception as e:  # noqa: BLE001
                print(f"batch {i//a.batch} failed ({str(e)[:120]}); using rules")
                got = {r: fallback(r) for r in chunk}
            for raw in chunk:
                resolved[raw] = got.get(raw) or fallback(raw)
            if (i // a.batch) % 5 == 0:
                print(f"  {min(i+a.batch,len(pending))}/{len(pending)} "
                      f"({(time.time()-started)/60:.1f} min)", flush=True)

    # Normalise and build the registry.
    groups: dict[str, dict] = {}
    by_raw: dict[str, dict] = {}
    for raw, info in resolved.items():
        canonical = fixed_canonical(info.get("canonical") or fallback(raw)["canonical"])
        if not canonical:
            canonical = norm(raw)
        gkey = canonical.lower()
        g = groups.setdefault(gkey, {"canonical": canonical, "types": Counter(),
                                     "countries": Counter(), "variants": set()})
        g["types"][info.get("type", "unknown")] += 1
        g["countries"][fixed_country(info.get("country", "unknown"))] += 1
        g["variants"].add(raw)
        by_raw[raw] = {"canonical": g["canonical"],
                       "type": info.get("type", "unknown"),
                       "country": fixed_country(info.get("country", "unknown"))}

    # Paper/author counts per canonical institution.
    paper_counts = Counter()
    author_counts = Counter()
    for p in papers:
        seen = set()
        for raw in p["affiliations"]:
            if not raw or not raw.strip():
                continue
            info = by_raw.get(norm(raw))
            if not info:
                continue
            c = info["canonical"]
            author_counts[c] += 1
            seen.add(c)
        for c in seen:
            paper_counts[c] += 1

    institutions = []
    used_slugs = set()
    for g in groups.values():
        c = g["canonical"]
        slug = slugify(c)
        if slug in used_slugs:
            slug += "-" + str(len(institutions) + 1)
        used_slugs.add(slug)
        types = g["types"]
        countries = g["countries"]
        # Prefer a known country when there is a tie/unknown.
        known = [(k, v) for k, v in countries.items() if k != "unknown"]
        country = max(known, key=lambda kv: kv[1])[0] if known else "unknown"
        institutions.append({
            "id": f"inst-{len(institutions)+1:04d}",
            "canonical": c,
            "slug": slug,
            "type": types.most_common(1)[0][0] if types else "unknown",
            "country": country,
            "variants": sorted(g["variants"])[:20],
            "papers": paper_counts.get(c, 0),
            "authors": author_counts.get(c, 0),
        })
    institutions.sort(key=lambda x: (-x["papers"], x["canonical"]))
    for i, inst in enumerate(institutions):
        inst["id"] = f"inst-{i+1:04d}"
    # Re-point by_raw at the final canonical spelling.
    canon_by_key = {x["canonical"].lower(): x["canonical"] for x in institutions}
    for raw, info in by_raw.items():
        info["canonical"] = canon_by_key.get(info["canonical"].lower(), info["canonical"])

    out = {"institutions": institutions, "by_raw": by_raw}
    config.AFFILIATIONS_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                        encoding="utf8")
    meta = json.loads(config.META_JSON.read_text()) if config.META_JSON.exists() else {}
    meta["affiliations"] = {
        "distinct_raw": len(freq), "canonical": len(institutions),
        "from_alias": alias_n, "from_llm": len(pending), "rules_fallback": rules_n,
        "method": "rules-only" if a.rules_only else "alias+model",
        "provider": config.provider(), "model": config.model(),
        "seconds": round(time.time() - started, 1),
    }
    config.META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf8")
    print(f"wrote {config.AFFILIATIONS_JSON}: {len(institutions)} institutions, "
          f"{len(by_raw)} raw strings")


if __name__ == "__main__":
    main()
