import json

import numpy as np
import pytest

from enrich import affiliations, config, cluster, papers
from enrich.cache import digest
from enrich.sentences import split_sentences
from enrich.validate import (unsupported_numbers, validate_affiliations,
                             validate_brief, validate_paper, word_count)


def test_split_basic():
    assert len(split_sentences("We propose X. It works on Y! Does it?")) == 3


def test_split_abbrev_and_decimal():
    s = split_sentences("We use e.g. this, see Fig. 2. Accuracy is 3.14 here. We win.")
    assert len(s) == 3
    assert "3.14" in s[1]


def test_split_no_punctuation():
    assert split_sentences("A title without a period") == ["A title without a period"]


def test_number_guard():
    abstract = "We train on 18 models and reach 3.5 accuracy in 2026."
    assert unsupported_numbers("We compare 18 models at 3.5.", abstract) == []
    assert unsupported_numbers("We compare 24 models at 99.1.", abstract) == ["24", "99.1"]


def _paper_obj():
    return {
        "one_liner": "A short central claim about the method.",
        "plain_summary": [
            {"text": "The paper proposes a method.", "sources": [0]},
            {"text": "It evaluates the method on data.", "sources": [1]},
            {"text": "It reports clear improvements over the baseline.", "sources": [1, 2]},
        ],
        "tags": ["method", "evaluation", "robustness"],
        "paper_type": "method",
    }


def test_validate_paper_ok():
    assert validate_paper(_paper_obj(), ["a", "b", "c"]) == []


def test_validate_paper_bad_source():
    obj = _paper_obj()
    obj["plain_summary"][0]["sources"] = [9]
    errs = validate_paper(obj, ["a", "b", "c"])
    assert any("out of range" in e for e in errs)


def test_validate_paper_long_one_liner():
    obj = _paper_obj()
    obj["one_liner"] = " ".join(["word"] * 30)
    assert any(">25" in e for e in validate_paper(obj, ["a", "b", "c"]))


def test_brief_validation():
    body = " ".join(["This cluster studies an important topic in detail."] * 26)
    good = body + " [123, 456]"
    errs = validate_brief(good, {123, 456})
    # Only the final sentence has a citation, so the earlier ones must fail.
    assert errs
    sentences = " ".join(["This sentence studies an important topic in detail [123]."] * 26)
    assert validate_brief(sentences, {123}) == []


def test_brief_rejects_unknown_id_and_digits():
    sentence = "This studies 12 things [999]."
    errs = validate_brief(" ".join([sentence] * 30), {123})
    assert any("unknown ids" in e for e in errs)


def test_alias_lookup():
    hit = affiliations.rule_lookup("Shanghai Jiaotong University")
    assert hit["canonical"] == "Shanghai Jiao Tong University"
    assert hit["country"] == "China"
    assert affiliations.first_institution("UCLA | Tencent Hunyuan") == "UCLA"


def test_digest_stability():
    a = digest("x", "y")
    assert a == digest("x", "y")
    assert a != digest("x", "z")
    assert len(a) == 64


def _synthetic_papers(n=400):
    out = []
    for i in range(n):
        out.append({
            "id": i, "title": f"Paper {i}", "abstract": "An abstract.",
            "track": ["Main Track", "Datasets & Benchmarks"][i % 2],
            "presentation_type": ["Poster", "Oral", "Spotlight"][i % 3],
            "primary_area": "" if i % 5 == 0 else "Computer Vision->X",
            "poster_session": ["Sydney Poster Session 1", "Paris Poster Session 2", ""][i % 3],
        })
    return out


def test_stratified_covers_cells():
    papers_ = _synthetic_papers(400)
    sample = papers.stratified(papers_, 100, seed=1)
    assert len(sample) == 100
    assert len({(p["track"], p["presentation_type"], bool(p["primary_area"]),
                papers.hub_of(p)) for p in sample}) >= 12


def test_kmeans_finds_blobs():
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(loc, 0.05, size=(40, 8)) for loc in
                   [0, 3, 6, 9]]).astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    assign, C = cluster.spherical_kmeans(X, 4, seed=1)
    assert len(set(assign.tolist())) == 4
    assert C.shape == (4, 8)


def test_force_layout_bounds():
    rng = np.random.default_rng(0)
    C = rng.normal(size=(30, 8)).astype(np.float32)
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    xy = cluster.force_layout(C, k=4, iters=50)
    assert xy.shape == (30, 2)
    assert np.abs(xy).max() <= 1.0001


def test_affiliation_validation():
    obj = {"items": [{"index": 0, "canonical": "Massachusetts Institute of Technology",
                      "type": "academia", "country": "United States"}]}
    assert validate_affiliations(obj, ["MIT"]) == []
    bad = {"items": [{"index": 0, "canonical": "", "type": "charity",
                      "country": "United States"}]}
    assert validate_affiliations(bad, ["MIT"])


def test_word_count():
    assert word_count("one two three") == 3
