"""Two-level clustering and a deterministic 2D layout.

No sklearn/umap dependency:
  * spherical k-means (numpy, seeded) for ~150 topics,
  * scipy hierarchical clustering of topic centroids for ~16 themes,
  * a seeded force layout over topic centroids, then a Gaussian scatter of papers
    inside their topic (keeps clusters readable at map scale).
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np

from . import config


def kmeans_plus_plus(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = len(X)
    first = int(rng.integers(n))
    centers = [X[first]]
    best = X @ X[first]
    for _ in range(1, k):
        d = np.clip(1.0 - best, 0.0, None) ** 2
        total = d.sum()
        if total <= 0:
            idx = int(rng.integers(n))
        else:
            idx = int(rng.choice(n, p=d / total))
        centers.append(X[idx])
        best = np.maximum(best, X @ X[idx])
    return np.stack(centers)


def spherical_kmeans(X: np.ndarray, k: int, seed: int = 42, iters: int = 60,
                     sample_weight: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    C = kmeans_plus_plus(X, k, rng)
    C /= np.linalg.norm(C, axis=1, keepdims=True) + 1e-9
    assign = np.zeros(len(X), dtype=np.int32)
    for it in range(iters):
        sims = X @ C.T
        new = sims.argmax(1).astype(np.int32)
        if it and np.array_equal(new, assign):
            break
        assign = new
        for j in range(k):
            m = assign == j
            if not m.any():
                # re-seed an empty cluster at the worst-fitting point
                worst = int(np.argmin(sims.max(1)))
                C[j] = X[worst]
                assign[worst] = j
                continue
            w = sample_weight[m] if sample_weight is not None else None
            if w is None:
                c = X[m].mean(0)
            else:
                c = (X[m] * w[:, None]).sum(0) / max(w.sum(), 1e-9)
            C[j] = c / (np.linalg.norm(c) + 1e-9)
    return assign, C


def prune_topics(X: np.ndarray, assign: np.ndarray, C: np.ndarray,
                 min_size: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """Drop tiny clusters and re-point their members at the nearest surviving centroid."""
    while True:
        counts = np.bincount(assign, minlength=len(C))
        tiny = np.where(counts < min_size)[0]
        if len(tiny) == 0 or len(C) - len(tiny) < 100:
            return assign, C
        keep = np.setdiff1d(np.arange(len(C)), tiny)
        remap = {int(old): i for i, old in enumerate(keep)}
        C2 = C[keep]
        Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
        Cn = C2 / (np.linalg.norm(C2, axis=1, keepdims=True) + 1e-9)
        sims = Xn @ Cn.T
        new_assign = sims.argmax(1).astype(np.int32)
        # Keep papers that were in a surviving cluster where they already are.
        for old, new in remap.items():
            new_assign[assign == old] = new
        assign, C = new_assign, C2


def themes_from_topics(C: np.ndarray, topic_sizes: np.ndarray, n_themes: int = 16,
                       seed: int = 42) -> np.ndarray:
    """Weighted spherical k-means over topic centroids.

    Hierarchical linkage on high-dimensional centroids produced one giant theme and
    a long tail of 1-topic themes; weighting by papers keeps themes comparable.
    """
    labels, _ = spherical_kmeans(C, n_themes, seed=seed, iters=120,
                                 sample_weight=topic_sizes.astype(float))
    labels = labels.astype(np.int32)
    # Merge 1-topic / very small themes into the nearest remaining theme.
    Cn = C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)
    for _ in range(10):
        active = sorted(set(int(x) for x in labels))
        counts = {t: float(topic_sizes[labels == t].sum()) for t in active}
        tiny = [t for t in active if counts[t] < 100 or int((labels == t).sum()) < 2]
        if not tiny or len(active) - len(tiny) < 12:
            break
        cents = {}
        for t in active:
            m = labels == t
            c = (Cn[m] * topic_sizes[m, None]).sum(0)
            cents[t] = c / (np.linalg.norm(c) + 1e-9)
        for t in tiny:
            if t not in cents:
                continue
            options = [(float(cents[t] @ cents[u]), u) for u in active
                       if u != t and u in cents and u not in tiny]
            if not options:
                continue
            _, best = max(options)
            labels[labels == t] = best
    return labels


def pca2(X: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(0)
    U, S, _ = np.linalg.svd(Xc, full_matrices=False)
    return (U[:, :2] * S[:2]).astype(np.float32)


def force_layout(C: np.ndarray, k: int = 8, iters: int = 900, seed: int = 42) -> np.ndarray:
    n = len(C)
    Cn = C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)
    sims = Cn @ Cn.T
    np.fill_diagonal(sims, -2.0)
    nn = np.argsort(-sims, axis=1)[:, :k]
    W = np.zeros((n, n), dtype=np.float32)
    for i in range(n):
        for j in nn[i]:
            W[i, j] = max(0.05, float(sims[i, j]))
    W = np.maximum(W, W.T)
    X = pca2(Cn)
    X /= X.std(0, keepdims=True) + 1e-9
    X *= 0.8
    target = 0.55
    for it in range(iters):
        diff = X[None, :, :] - X[:, None, :]            # n x n x 2
        dist = np.linalg.norm(diff, axis=2) + 1e-6
        attr = (W * (dist - target) / dist)[:, :, None] * diff
        rep = (1.0 - W * 0.0) * (1.0 / (1.0 + dist ** 2))
        np.fill_diagonal(rep, 0.0)
        repf = -(rep / dist)[:, :, None] * diff
        step = attr.sum(1) / np.maximum(1.0, W.sum(1)[:, None]) + repf.sum(1) / n
        lr = 0.06 * (1.0 - it / iters) + 0.005
        X += lr * step
        X -= X.mean(0)
        s = X.std(0).mean() + 1e-9
        X /= s
    X -= X.mean(0)
    X /= (np.abs(X).max() + 1e-9)
    return X.astype(np.float32)


def slug(s: str) -> str:
    import re

    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "topic"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topics", type=int, default=150)
    ap.add_argument("--themes", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-size", type=int, default=12)
    a = ap.parse_args()
    config.ensure_dirs()

    papers = json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))
    dedupe = json.loads((config.ENRICHED / "dedupe.json").read_text())
    X = np.load(config.EMBEDDINGS)
    unique = dedupe["unique"]
    id_to_u = {int(k): int(v) for k, v in dedupe["id_to_unique"].items()}
    assert len(X) == len(unique), (X.shape, len(unique))

    print(f"k-means: {len(X)} x {X.shape[1]} -> {a.topics}")
    assign, C = spherical_kmeans(X, a.topics, a.seed)
    assign, C = prune_topics(X, assign, C, a.min_size)
    sizes = np.bincount(assign, minlength=len(C))
    # Drop any still-empty centroids and renumber deterministically by size.
    keep = np.argsort(-sizes)
    remap = {int(old): i for i, old in enumerate(keep)}
    C = C[keep]
    assign = np.array([remap[int(v)] for v in assign], dtype=np.int32)
    sizes = np.bincount(assign, minlength=len(C))
    k = len(C)
    print(f"topics: {k}  sizes min/median/max {sizes.min()}/{int(np.median(sizes))}/{sizes.max()}")

    theme_of_topic = themes_from_topics(C, sizes, a.themes)
    # Renumber themes by total paper count, descending.
    tcount = np.bincount(theme_of_topic, minlength=theme_of_topic.max() + 1)
    order = np.argsort(-tcount)
    tmap = {int(old): i for i, old in enumerate(order) if tcount[old] > 0}
    theme_of_topic = np.array([tmap[int(v)] for v in theme_of_topic], dtype=np.int32)
    nt = len(tmap)
    print(f"themes: {nt}  sizes {np.bincount(theme_of_topic, minlength=nt).tolist()}")

    centers = force_layout(C, k=min(8, max(2, k - 1)), seed=a.seed)

    # Scatter papers around their topic centre, radius scaled by distance to centre.
    sims = (X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)) @ C.T
    own = sims[np.arange(len(X)), assign]
    pos = np.zeros((len(X), 2), dtype=np.float32)
    sigma = 0.045
    for t in range(k):
        idx = np.where(assign == t)[0]
        rng = np.random.default_rng(a.seed * 1000 + t)
        off = rng.normal(0, 1, size=(len(idx), 2))
        off = np.clip(off, -2.2, 2.2)
        # A little more spread for weakly-fitting papers, but bounded.
        spread = sigma * (0.7 + 0.6 * np.clip(1.0 - own[idx], 0, 1))
        pos[idx] = centers[t] + off * spread[:, None]
    pos -= pos.mean(0)
    pos /= (np.abs(pos).max() + 1e-9)

    # Build output.
    palette = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#76b7b2", "#edc948",
               "#b07aa1", "#ff9da7", "#9c755f", "#bab0ac", "#1f77b4", "#ff7f0e",
               "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f",
               "#bcbd22", "#17becf"]
    themes = []
    for ti in range(nt):
        topics_in = np.where(theme_of_topic == ti)[0]
        n = int(sizes[topics_in].sum())
        themes.append({"id": f"th{ti + 1:02d}", "slug": f"theme-{ti + 1:02d}",
                       "color": palette[ti % len(palette)], "count": n,
                       "topics": [f"tp{int(t) + 1:03d}" for t in topics_in],
                       "label": "", "description": "", "brief": "", "cites": [],
                       "center": [float(x) for x in np.average(centers[topics_in], axis=0,
                                                               weights=sizes[topics_in])]})
    topics = []
    for t in range(k):
        ti = int(theme_of_topic[t])
        topics.append({"id": f"tp{t + 1:03d}", "theme": themes[ti]["id"],
                       "count": int(sizes[t]), "label": "", "description": "", "brief": "",
                       "cites": [], "center": [float(x) for x in centers[t]]})

    paper_assign = {}
    for p in papers:
        uid = id_to_u[p["id"]]
        t = int(assign[uid])
        paper_assign[str(p["id"])] = {
            "u": uid,
            "x": round(float(pos[uid, 0]), 5),
            "y": round(float(pos[uid, 1]), 5),
            "topic": topics[t]["id"],
            "theme": topics[t]["theme"],
            "sim": round(float(sims[uid, t]), 4),
        }

    out = {"method": "spherical k-means + centroid force layout",
           "seeds": {"kmeans": a.seed, "layout": a.seed},
           "themes": themes, "topics": topics, "papers": paper_assign}
    config.CLUSTERS_JSON.write_text(json.dumps(out, ensure_ascii=False), encoding="utf8")

    meta = json.loads(config.META_JSON.read_text()) if config.META_JSON.exists() else {}
    meta["clustering"] = {"topics": k, "themes": nt, "seed": a.seed,
                          "topic_min_size": a.min_size,
                          "topic_sizes": {"min": int(sizes.min()), "median": int(np.median(sizes)),
                                          "max": int(sizes.max())},
                          "method": out["method"]}
    config.META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf8")

    preview(pos, assign, theme_of_topic, centers, config.ENRICHED / "layout_preview.png")
    print("wrote", config.CLUSTERS_JSON)


def preview(pos, assign, theme_of_topic, centers, path) -> None:
    """QA image, not shipped to the site."""
    from PIL import Image, ImageDraw

    W, H, pad = 1200, 900, 24
    img = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(img)
    palette = [(78, 121, 167), (242, 142, 43), (89, 161, 79), (225, 87, 89),
               (118, 183, 178), (237, 201, 72), (176, 122, 161), (255, 157, 167),
               (156, 117, 95), (186, 176, 172), (31, 119, 180), (255, 127, 14),
               (44, 160, 44), (214, 39, 40), (148, 103, 189), (140, 86, 75)]
    for i, (x, y) in enumerate(pos):
        xx = int((x + 1) / 2 * (W - 2 * pad) + pad)
        yy = int((1 - (y + 1) / 2) * (H - 2 * pad) + pad)
        dr.ellipse([xx - 1, yy - 1, xx + 1, yy + 1],
                   fill=palette[int(theme_of_topic[assign[i]]) % len(palette)])
    for t, (x, y) in enumerate(centers):
        xx = int((x + 1) / 2 * (W - 2 * pad) + pad)
        yy = int((1 - (y + 1) / 2) * (H - 2 * pad) + pad)
        dr.line([xx - 3, yy, xx + 3, yy], fill="black")
        dr.line([xx, yy - 3, xx, yy + 3], fill="black")
    img.save(path)


if __name__ == "__main__":
    main()
