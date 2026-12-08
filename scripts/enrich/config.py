"""Paths and environment loading. No third-party dependencies."""
from __future__ import annotations

import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
ROOT = PKG.parents[1]          # scripts/enrich -> repo root
DATA = ROOT / "data"
ENRICHED = DATA / "enriched"
CACHE = PKG / ".cache"

PAPERS_JSON = DATA / "papers.json"
EMBEDDINGS = ENRICHED / "embeddings.npy"
ABSTRACT_EMB = ENRICHED / "abstract_emb.npy"
SENTENCE_EMB = ENRICHED / "sentence_emb.npy"
SENTENCES_JSON = ENRICHED / "sentences.json"
CLUSTERS_JSON = ENRICHED / "clusters.json"
PAPERS_JSONL = ENRICHED / "papers.jsonl"
AFFILIATIONS_JSON = ENRICHED / "affiliations.json"
META_JSON = ENRICHED / "meta.json"
FAILURES_JSONL = ENRICHED / "failures.jsonl"
AUDIT_MD = ENRICHED / "AUDIT.md"
SAMPLE_DIR = ENRICHED / "sample"

PROMPT_VERSION = "v1"
SCHEMA_VERSION = "v1"


def load_env(path: Path | None = None) -> None:
    """Minimal .env reader. Existing environment variables win."""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def provider() -> str:
    return env("LLM_PROVIDER", "ollama").strip().lower()


def model() -> str:
    return env("LLM_MODEL", "qwen2.5:7b-instruct").strip()


def ensure_dirs() -> None:
    for p in (ENRICHED, CACHE, CACHE / "llm", SAMPLE_DIR):
        p.mkdir(parents=True, exist_ok=True)
