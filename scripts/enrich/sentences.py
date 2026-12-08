"""Deterministic abstract sentence splitting.

The LLM cites 0-based sentence indices; the site highlights those exact sentences,
so the split must be stable across runs and platforms.
"""
from __future__ import annotations

import re

# Abbreviations whose trailing period does not end a sentence. Lower-case keys.
_ABBREV = {
    "e.g", "i.e", "et al", "fig", "figs", "eq", "eqs", "eqn", "sec", "secs",
    "vs", "approx", "cf", "resp", "dr", "prof", "st", "no", "al", "inc",
    "ltd", "co", "corp", "ref", "refs", "tab", "w.r.t", "etc", "viz", "ca",
    "mr", "mrs", "ms", "ph.d", "u.s", "u.k", "e.u",
}

_SENTINEL = "\u0001"
_WS = re.compile(r"\s+")


def _protect(text: str) -> str:
    # Protect decimal points, e.g. 3.14, 1,000.5
    text = re.sub(r"(?<=\d)\.(?=\d)", _SENTINEL, text)
    # Protect known abbreviations and single-letter initials (J. Smith)
    def repl(m: re.Match) -> str:
        token = m.group(1)
        if token.lower() in _ABBREV:
            return token + _SENTINEL
        return m.group(0)

    text = re.sub(r"([A-Za-z][A-Za-z.&'-]{0,12})\.(?=\s|$)", repl, text)
    return text


def split_sentences(text: str) -> list[str]:
    """Split an abstract into sentences without changing their wording."""
    text = (text or "").strip()
    if not text:
        return []
    text = _WS.sub(" ", text)
    protected = _protect(text)
    parts = re.split(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])", protected)
    out: list[str] = []
    for part in parts:
        part = part.replace(_SENTINEL, ".").strip()
        part = _WS.sub(" ", part)
        if not part:
            continue
        # A very short fragment (e.g. "Yes.") is glued to the previous sentence.
        if out and len(part) < 4:
            out[-1] = out[-1] + " " + part
        else:
            out.append(part)
    # If splitting produced no terminal punctuation, still return the text.
    return out or [text]


def sentence_list(text: str) -> list[str]:
    return split_sentences(text)


if __name__ == "__main__":  # tiny manual check
    import json, sys

    rows = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
    for r in rows[:5]:
        print(len(split_sentences(r["abstract"])), r["title"][:60])
