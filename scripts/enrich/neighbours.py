"""Exact cosine top-8 neighbours over the unique paper embeddings."""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import config


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=1024)
    a = ap.parse_args()
    config.ensure_dirs()

    X = np.load(config.EMBEDDINGS)
    dedupe = json.loads((config.ENRICHED / "dedupe.json").read_text())
    unique = dedupe["unique"]
    id_to_u = {int(k): int(v) for k, v in dedupe["id_to_unique"].items()}
    assert len(X) == len(unique)

    rep_ids = [u["ids"][0] for u in unique]
    n = len(X)
    out_u: list[list[int]] = [[] for _ in range(n)]
    for start in range(0, n, a.chunk):
        end = min(n, start + a.chunk)
        sims = X[start:end] @ X.T
        rows = np.arange(end - start)
        sims[rows, np.arange(start, end)] = -2.0
        k = min(a.k, n - 1)
        idx = np.argpartition(-sims, k, axis=1)[:, :k]
        order = np.argsort(-np.take_along_axis(sims, idx, axis=1), axis=1)
        idx = np.take_along_axis(idx, order, axis=1)
        for r in range(end - start):
            out_u[start + r] = [int(x) for x in idx[r]]
        print(f"  {end}/{n}", flush=True)

    neighbours = {}
    for u, ids in enumerate(out_u):
        nids = [rep_ids[j] for j in ids]
        for pid in unique[u]["ids"]:
            neighbours[str(pid)] = nids
    (config.ENRICHED / "neighbours.json").write_text(
        json.dumps(neighbours, separators=(",", ":")), encoding="utf8")
    print("wrote neighbours for", len(neighbours), "papers")


if __name__ == "__main__":
    main()
