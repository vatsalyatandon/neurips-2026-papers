"""Generate labels, one-sentence descriptions and cited briefs for themes and topics."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time

import numpy as np

from . import config, llm, prompts
from .cache import Cache, digest
from .schema import BRIEF_OUTPUT, LABEL_OUTPUT
from .validate import validate_brief, validate_label


def representatives(ids, X, id_to_u, titles, abstracts, n=20, n_excerpt=4):
    uids = sorted({id_to_u[i] for i in ids})
    vecs = X[uids]
    c = vecs.mean(0)
    c /= np.linalg.norm(c) + 1e-9
    sims = vecs @ c
    order = np.argsort(-sims)
    # Map uids back to a representative id inside this cluster.
    by_uid = {}
    for i in ids:
        by_uid.setdefault(id_to_u[i], i)
    out = []
    for j in order[:n]:
        pid = by_uid[int(uids[int(j)])]
        out.append((pid, titles[pid], abstracts[pid][:400]))
    return out[:n], out[:n_excerpt]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--themes-only", action="store_true")
    ap.add_argument("--topics-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    config.load_env()
    config.ensure_dirs()

    clusters = json.loads(config.CLUSTERS_JSON.read_text(encoding="utf8"))
    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    titles = {p["id"]: p["title"] for p in papers}
    abstracts = {p["id"]: " ".join(p["abstract"].split()) for p in papers}
    dedupe = json.loads((config.ENRICHED / "dedupe.json").read_text())
    id_to_u = {int(k): int(v) for k, v in dedupe["id_to_unique"].items()}
    X = np.load(config.EMBEDDINGS)

    members: dict[str, list[int]] = {}
    for pid, info in clusters["papers"].items():
        members.setdefault(info["topic"], []).append(int(pid))
        members.setdefault(info["theme"], []).append(int(pid))

    targets = []
    if not a.topics_only:
        targets += [("theme", t) for t in clusters["themes"]]
    if not a.themes_only:
        targets += [("topic", t) for t in clusters["topics"]]
    if a.limit:
        targets = targets[: a.limit]

    cache = Cache("labels")
    todo = []
    for kind, obj in targets:
        ids = members.get(obj["id"], [])
        if not ids:
            continue
        reps, excerpts = representatives(ids, X, id_to_u, titles, abstracts)
        h = digest(kind, obj["id"], "\n".join(t for _, t, _ in reps),
                   prompts.LABEL_PROMPT_VERSION, config.model())
        if not a.force and cache.get(h):
            continue
        todo.append((kind, obj, ids, reps, excerpts, h))

    print(f"clusters {len(targets)}  label calls pending {len(todo)}")
    est = sum((len(" ".join(t for _, t, _ in reps)) / 3.6) + 300 for _, _, _, reps, _, _ in todo)
    print(f"estimated tokens: input {est/1e6:.2f}M  output {len(todo)*80/1e6:.2f}M")
    if a.dry_run:
        print("dry run: no model calls made")
        return
    if not a.confirm and len(targets) > 30:
        print("refusing the full labelling pass without --confirm (or use --limit/--dry-run)")
        sys.exit(2)
    health = llm.health()
    print("backend:", health)
    if not health.get("ready"):
        print("model not available")
        sys.exit(2)

    started = time.time()
    for n, (kind, obj, ids, reps, excerpts, h) in enumerate(todo, 1):
        label = None
        for attempt in range(3):
            try:
                out, usage = llm.generate_json(
                    prompts.LABEL_SYSTEM,
                    prompts.label_user(len(ids), [t for _, t, _ in reps],
                                       [e for _, _, e in excerpts]),
                    LABEL_OUTPUT, temperature=0.0, max_tokens=220)
                errs = validate_label(out)
                if len(out["label"].split()) > 5:
                    errs.append("label longer than 5 words")
                if len(out["description"].split()) > 28:
                    errs.append("description longer than 28 words")
                if errs:
                    raise ValueError("; ".join(errs))
                label = {"label": out["label"].strip(), "description": out["description"].strip()}
                cache.put(h, label, usage=usage)
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"label FAILED {kind} {obj['id']}: {str(e)[:120]}")
        if label:
            obj["label"] = label["label"]
            obj["description"] = label["description"]
        print(f"  [{n}/{len(todo)}] {kind} {obj['id']} {obj.get('label','')}", flush=True)

    # Briefs: themes and topics, cited.
    brief_targets = [("theme", t) for t in clusters["themes"]] + \
                    [("topic", t) for t in clusters["topics"]]
    if a.topics_only:
        brief_targets = [x for x in brief_targets if x[0] == "topic"]
    if a.themes_only:
        brief_targets = [x for x in brief_targets if x[0] == "theme"]
    bt = []
    for kind, obj in brief_targets:
        ids = members.get(obj["id"], [])
        if not ids:
            continue
        reps, _ = representatives(ids, X, id_to_u, titles, abstracts, n=18, n_excerpt=0)
        allowed = {pid for pid, _, _ in reps}
        h = digest(kind, obj["id"], obj.get("label", ""), obj.get("description", ""),
                   "\n".join(t for _, t, _ in reps),
                   prompts.BRIEF_PROMPT_VERSION, config.model())
        if not a.force and cache.get(h):
            continue
        bt.append((kind, obj, ids, reps, allowed, h))
    print(f"briefs pending {len(bt)}")

    for n, (kind, obj, ids, reps, allowed, h) in enumerate(bt, 1):
        for attempt in range(3):
            try:
                out, usage = llm.generate_json(
                    prompts.BRIEF_SYSTEM,
                    prompts.brief_user(obj.get("label", kind), obj.get("description", ""),
                                       len(ids), [(pid, t, e[:300]) for pid, t, e in reps]),
                    BRIEF_OUTPUT, temperature=0.0, max_tokens=650)
                brief = out["brief"].strip()
                errs = validate_brief(brief, allowed)
                if errs:
                    raise ValueError("; ".join(errs[:5]))
                cits = sorted({int(x) for x in re.findall(r"\d+", brief)})
                obj["brief"] = brief
                obj["cites"] = [x for x in cits if x in allowed]
                cache.put(h, {"brief": brief, "cites": obj["cites"]}, usage=usage)
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"brief FAILED {kind} {obj['id']}: {str(e)[:140]}")
        if n % 5 == 0:
            print(f"  brief {n}/{len(bt)}  ({(time.time()-started)/60:.1f} min)", flush=True)
            config.CLUSTERS_JSON.write_text(json.dumps(clusters, ensure_ascii=False),
                                            encoding="utf8")

    # Disambiguate duplicate labels.
    seen = {}
    for obj in clusters["themes"] + clusters["topics"]:
        lab = obj.get("label") or ""
        if not lab:
            continue
        if lab.lower() in seen:
            obj["label"] = f"{lab} ({obj['id']})"
        else:
            seen[lab.lower()] = obj["id"]
    config.CLUSTERS_JSON.write_text(json.dumps(clusters, ensure_ascii=False), encoding="utf8")
    print(f"wrote {config.CLUSTERS_JSON}")


if __name__ == "__main__":
    main()
