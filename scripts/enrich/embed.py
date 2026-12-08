"""Local embeddings for paper texts, abstracts and abstract sentences.

Uses transformers directly (no sentence-transformers dependency):
  BAAI/bge-small-en-v1.5, mean pooling, L2-normalised, 384 dimensions.

Outputs (data/enriched/):
  embeddings.npy     unique (title + abstract) vectors, float32
  abstract_emb.npy   unique abstract vectors, float32
  sentence_emb.npy   every abstract sentence vector, float16
  sentences.json     id -> [sentence, ...]
  sentence_index.json id -> [offset, count] into sentence_emb.npy
  dedupe.json        unique rows, representative ids, id -> unique index
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

from . import config
from .sentences import split_sentences

MODEL = "BAAI/bge-small-en-v1.5"


def load_papers() -> list[dict]:
    return json.loads(config.PAPERS_JSON.read_text(encoding="utf8"))


def dedupe(papers: list[dict]) -> dict:
    """Collapse textually identical rows (the Bridging-the-Future hub repeats)."""
    index: dict[tuple[str, str], int] = {}
    unique: list[dict] = []
    id_to_unique: dict[str, int] = {}
    for p in papers:
        key = (" ".join(p["title"].split()).lower(), " ".join(p["abstract"].split()))
        if key not in index:
            index[key] = len(unique)
            unique.append({"key": key, "ids": [], "title": p["title"], "abstract": p["abstract"]})
        uid = index[key]
        unique[uid]["ids"].append(p["id"])
        id_to_unique[str(p["id"])] = uid
    return {"unique": unique, "id_to_unique": id_to_unique}


_LOADED = None


def _trust_os_store() -> None:
    """Corporate TLS interception: use the macOS trust store instead of certifi."""
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass
    import os
    os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "60")
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")


def load_model():
    global _LOADED
    if _LOADED is None:
        _trust_os_store()
        import torch
        from transformers import AutoModel, AutoTokenizer

        # CPU by default: Ollama keeps the 7B model resident on the GPU and the
        # M5's 24 GB of unified memory cannot hold both comfortably.
        device = os.environ.get("EMBED_DEVICE", "cpu")
        tok = AutoTokenizer.from_pretrained(MODEL)
        model = AutoModel.from_pretrained(MODEL).to(device).eval()
        _LOADED = (tok, model, device)
    return _LOADED


def encode(texts: list[str], batch_size: int = 32, max_length: int = 512) -> np.ndarray:
    import torch

    tok, model, device = load_model()
    out: list[np.ndarray] = []
    t0 = time.time()
    with torch.inference_mode():
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            enc = tok(batch, padding=True, truncation=True, max_length=max_length,
                      return_tensors="pt").to(device)
            hidden = model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).to(hidden.dtype)
            vec = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-6)
            vec = torch.nn.functional.normalize(vec, p=2, dim=1)
            out.append(vec.float().cpu().numpy())
            if (i // batch_size) % 20 == 0:
                done = i + len(batch)
                rate = done / max(1e-6, time.time() - t0)
                print(f"  {done}/{len(texts)}  ({rate:.1f}/s)", flush=True)
    return np.vstack(out).astype(np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--limit", type=int, default=0, help="debug: only first N unique texts")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    config.ensure_dirs()

    if config.EMBEDDINGS.exists() and not a.force:
        print("embeddings already exist; use --force to rebuild")
        return

    papers = load_papers()
    d = dedupe(papers)
    unique = d["unique"][: a.limit or None]
    print(f"papers {len(papers)}  unique texts {len(d['unique'])}  encoding {len(unique)}")

    texts = [u["title"] + "\n\n" + u["abstract"] for u in unique]
    emb = encode(texts, a.batch_size)
    np.save(config.EMBEDDINGS, emb)
    del texts

    abstracts = [u["abstract"] for u in unique]
    aemb = encode(abstracts, a.batch_size)
    np.save(config.ABSTRACT_EMB, aemb)
    del abstracts

    # Sentence vectors for the support guard, computed on unique abstracts only.
    sentences: dict[str, list[str]] = {}
    for p in papers:
        sentences[str(p["id"])] = split_sentences(p["abstract"])
    unique_sentences: list[str] = []
    unique_index: dict[int, list[int]] = {}
    rep_of: dict[int, int] = {}
    for u in unique:
        rep = u["ids"][0]
        for pid in u["ids"]:
            rep_of[pid] = rep
        sents = sentences[str(rep)]
        off = len(unique_sentences)
        unique_sentences.extend(sents)
        unique_index[rep] = [off, len(sents)]
    print(f"sentences {len(unique_sentences)}")
    semb = encode(unique_sentences, 64, max_length=256).astype(np.float16)
    np.save(config.SENTENCE_EMB, semb)

    sentence_index = {str(p["id"]): unique_index[rep_of[p["id"]]] for p in papers}

    config.SENTENCES_JSON.write_text(json.dumps(sentences, ensure_ascii=False), encoding="utf8")
    (config.ENRICHED / "sentence_index.json").write_text(
        json.dumps(sentence_index), encoding="utf8")
    d_save = {"unique": [{"ids": u["ids"]} for u in unique],
              "id_to_unique": d["id_to_unique"]}
    (config.ENRICHED / "dedupe.json").write_text(
        json.dumps(d_save, ensure_ascii=False), encoding="utf8")

    meta = json.loads(config.META_JSON.read_text()) if config.META_JSON.exists() else {}
    import torch

    model_obj = _LOADED[1] if _LOADED else None
    meta["embedding"] = {
        "model": MODEL,
        "revision": getattr(getattr(model_obj, "config", None), "_commit_hash", None),
        "library": f"transformers {__import__('transformers').__version__}",
        "torch": torch.__version__,
        "device": "mps" if torch.backends.mps.is_available() else "cpu",
        "dim": int(emb.shape[1]),
        "pooling": "mean, L2 normalised",
        "unique_texts": len(unique),
        "papers": len(papers),
    }
    config.META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf8")
    print("wrote", config.EMBEDDINGS, emb.shape)


if __name__ == "__main__":
    main()
