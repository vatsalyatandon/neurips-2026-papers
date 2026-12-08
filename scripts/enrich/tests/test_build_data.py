import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"


def run_build() -> None:
    subprocess.run([sys.executable, "scripts/build_data.py"], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)


def test_build_outputs():
    run_build()
    index = json.loads((SITE / "public/data/index.json").read_text())
    rows = index["papers"]
    assert index["count"] == 9142
    assert len(rows) == 9142
    assert len({r[0] for r in rows}) == 9142
    assert all(len(r) == 12 for r in rows)
    assert all(r[1].strip() for r in rows)

    manifest = json.loads((SITE / "public/data/manifest.json").read_text())
    assert len(manifest["ids"]) == 9142
    assert manifest["shards"] >= 1
    for i in range(manifest["shards"]):
        shard = SITE / f"public/data/shards/{i:02d}.json"
        assert shard.exists()


def test_budgets():
    run_build()
    # Regression bounds: index + lookups drive the map; the papers/triage pages also
    # load search. Measured combined gzip is ~1.38 MB with full extractive coverage.
    for name, limit in [("index.json", 950_000), ("search.json", 650_000)]:
        raw = (SITE / f"public/data/{name}").read_bytes()
        gz = len(gzip.compress(raw, 9))
        assert gz < limit, (name, gz)


def test_lookups_shapes():
    run_build()
    lookups = json.loads((SITE / "src/data/lookups.json").read_text())
    if lookups["themes"]:
        assert 12 <= len(lookups["themes"]) <= 20
    if lookups["topics"]:
        assert 120 <= len(lookups["topics"]) <= 200
    assert lookups["paper_types"]
    assert lookups["sectors"] == ["academia", "industry", "mixed", "unknown"]
    assert len(lookups["sessions"]) == 18
    for s in lookups["sessions"]:
        assert s["utc"].endswith("Z")
        assert s["local"]
