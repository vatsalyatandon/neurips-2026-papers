"""Per-item JSON cache keyed by a content hash. Makes every run resumable."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import config


def digest(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf8"))
        h.update(b"\x00")
    return h.hexdigest()


class Cache:
    def __init__(self, subdir: str = "llm"):
        self.root = config.CACHE / subdir
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> dict | None:
        p = self.path(key)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf8"))
        except json.JSONDecodeError:
            return None

    def put(self, key: str, value: dict, **meta) -> None:
        p = self.path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {"key": key, "created": int(time.time()), **meta, "value": value}
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        tmp.replace(p)
