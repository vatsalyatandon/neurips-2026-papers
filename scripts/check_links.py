#!/usr/bin/env python3
"""Check internal links and assets in site/dist. External links are not fetched."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
HREF = re.compile(r'(?<![\w-])(?:href|src)\s*=\s*"([^"]+)"', re.I)
SKIP = ("http://", "https://", "//", "mailto:", "tel:", "javascript:", "data:")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", default=str(ROOT / "site" / "dist"))
    ap.add_argument("--base", default="/", help="deploy base path, e.g. /neurips-2026-papers/")
    a = ap.parse_args()
    dist = Path(a.dist)
    if not dist.exists():
        sys.exit(f"{dist} does not exist; run the site build first")
    base = "/" + a.base.strip("/")
    if base != "/":
        base += "/"

    broken = []
    checked = 0
    for page in dist.rglob("*.html"):
        text = page.read_text(encoding="utf8", errors="replace")
        for raw in HREF.findall(text):
            if not raw or raw.startswith(SKIP) or raw.startswith("#"):
                continue
            parts = urlsplit(raw)
            path = unquote(parts.path)
            if not path:
                continue
            if path.startswith("//"):
                continue
            if path.startswith("/"):
                if base != "/" and not path.startswith(base):
                    broken.append((page, raw, "outside base"))
                    continue
                rel = path[len(base):] if base != "/" else path[1:]
            else:
                rel = str((page.parent / path).relative_to(dist))
            rel = rel.replace("\\", "/")
            target = dist / rel
            candidates = [target]
            if rel.endswith("/") or target.is_dir():
                candidates = [target / "index.html"]
            elif not target.suffix:
                candidates = [target / "index.html", target.with_suffix(".html")]
            checked += 1
            if not any(c.exists() for c in candidates):
                broken.append((page.relative_to(dist), raw, rel))
    print(f"checked {checked:,} internal links in {sum(1 for _ in dist.rglob('*.html')):,} pages")
    if broken:
        for page, raw, rel in broken[:60]:
            print(f"  {page}: {raw}  ->  {rel}")
        print(f"{len(broken)} broken internal link(s)")
        sys.exit(1)
    print("all internal links resolve")


if __name__ == "__main__":
    main()
