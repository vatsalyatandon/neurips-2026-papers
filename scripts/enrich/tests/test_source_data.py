import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_source_rows():
    rows = json.loads((ROOT / "data/papers.json").read_text())
    assert len(rows) == 9142
    assert len({r["id"] for r in rows}) == 9142
    assert all(r["abstract"].strip() for r in rows)
    assert all(r["title"].strip() for r in rows)
    assert all(len(r["authors"]) == len(r["affiliations"]) for r in rows)
    assert sum(1 for r in rows if not r["primary_area"]) == 631
    assert sum(1 for r in rows if not r["openreview_url"]) == 148


def test_session_format():
    rows = json.loads((ROOT / "data/papers.json").read_text())
    sess = {r["poster_session"] for r in rows if r["poster_session"]}
    assert len(sess) == 18
    for s in sess:
        assert s.split()[0] in {"Sydney", "Atlanta", "Paris"}
        assert "Poster Session" in s
    for r in rows:
        if r["poster_start"]:
            assert r["poster_start"].endswith("-08:00")
