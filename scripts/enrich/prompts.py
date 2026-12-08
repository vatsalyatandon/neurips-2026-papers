"""Prompt builders. Version strings participate in the cache key."""
from __future__ import annotations

PAPER_PROMPT_VERSION = "paper-v2"
AFFIL_PROMPT_VERSION = "affil-v2"
LABEL_PROMPT_VERSION = "label-v1"
BRIEF_PROMPT_VERSION = "brief-v1"

PAPER_SYSTEM = """You summarise a NeurIPS abstract. You must use ONLY the supplied title and abstract.
Rules:
- Never add facts, numbers, datasets, baselines, results, or claims that are not explicitly in the abstract.
- Do not infer the authors' opinions, impact, or future work.
- If the abstract does not state something, leave it out.
- Plain English. Short sentences. No marketing language.
- The one_liner MUST be one complete declarative sentence with a subject and a finite verb,
  at most 25 words. Never a question, a title, a noun phrase, an imperative, or a sentence
  starting with "Introducing", "We introduce", "This paper", or "Training".
- Return JSON only, exactly matching the requested schema."""

PAPER_USER = """TITLE:
{title}

ABSTRACT, split into sentences numbered from 0:
{abstract}

Produce:
1. one_liner: one complete declarative sentence (subject + finite verb) stating the central claim, at most 25 words, using only the abstract. Never a question, title, noun phrase, imperative, or a sentence starting with "Introducing", "We introduce", "This paper", or "Training".
2. plain_summary: 3 or 4 plain-language sentences. For each sentence, "sources" lists the 0-based indices of the abstract sentences that support it. Every source index must exist. Do not add information that is not in those source sentences.
3. tags: 3 to 5 short topical tags, 1-3 words each, lower case, no punctuation.
4. paper_type: exactly one of method, benchmark_or_dataset, theory, application, position, other.
"""

AFFIL_SYSTEM = """You normalise author affiliations for a conference dataset.
For each input string return the official English institution name, its type, and the country where the institution is located.
- Use "unknown" rather than guessing. Country should be a plain country name, or "unknown".
- type is one of: academia, industry, government, non-profit, unknown.
- If a string contains several institutions, use the first one.
- Keep the same order as the input. Return JSON only."""

AFFIL_USER = """Normalise these affiliation strings, numbered from 0:
{items}

Return {{"items": [...]}} with exactly one object per input, in the same order, each containing:
index (the input number), canonical (official English name), type, country.
Do not skip or merge inputs."""

LABEL_SYSTEM = """You name clusters of NeurIPS papers. Use ONLY the supplied titles and abstract excerpts.
Do not add facts or claims that are not present. Return JSON only."""

LABEL_USER = """Cluster of {count} papers on a conference map.

Representative titles:
{titles}

Excerpts:
{excerpts}

Give:
- label: at most 4 words, specific to this cluster.
- description: one sentence, at most 25 words, saying what these papers have in common, based only on the text above.
"""

BRIEF_SYSTEM = """You write short overviews of clusters of NeurIPS papers using ONLY the supplied titles and abstract excerpts.
Rules:
- Every sentence must end with a citation list of the paper ids it is based on, like [1234, 5678].
- Cite only the supplied ids.
- Do not invent numbers, datasets, results, or external facts. Do not use digits except in citation lists.
- Do not praise or evaluate the papers. Describe what they study or propose.
- 150 to 250 words. Return JSON only."""

BRIEF_USER = """Cluster: {label}
{description}

Papers ({count} total). Id | title | excerpt:
{papers}

Write a 150-250 word overview for a reader deciding whether to explore this cluster.
Every sentence must end with the ids it rests on, for example: "Several papers study X [1234, 5678]."
"""


def paper_user(title: str, sentences: list[str]) -> str:
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    return PAPER_USER.format(title=title.strip(), abstract=numbered)


def affil_user(items: list[str]) -> str:
    return AFFIL_USER.format(items="\n".join(f"{i}. {x}" for i, x in enumerate(items)))


def label_user(count: int, titles: list[str], excerpts: list[str]) -> str:
    return LABEL_USER.format(count=count,
                             titles="\n".join(f"- {t}" for t in titles),
                             excerpts="\n".join(f"- {e}" for e in excerpts))


def brief_user(label: str, description: str, count: int, papers: list[tuple[int, str, str]]) -> str:
    rows = "\n".join(f"{pid} | {title} | {excerpt}" for pid, title, excerpt in papers)
    return BRIEF_USER.format(label=label, description=description, count=count, papers=rows)
