# Enrichment audit

Date: 2026-12-08. Model: local Ollama `llama3.2:latest` (3B), `format: json`, temperature 0.
Embeddings: `BAAI/bge-small-en-v1.5` (revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`),
mean-pooled, L2-normalised, CPU.

## Scope

A stratified 200-paper sample (track × presentation type × blank-area × hub, minimum one per
populated cell) was generated first. All 200 passed schema validation; **0 failures**. Automated
checks run on every item: JSON schema, 3–4 summary sentences with in-range source indices, 3–5 tags,
type enum, a **number guard** (no digit may appear that is not in the abstract) and an
**embedding-support guard** (cosine between each generated sentence and its cited abstract
sentences ≥ 0.40).

| Check | Result |
|---|---|
| Items generated | 200 / 200 |
| Schema/range failures after retries | 0 |
| Invented numbers caught by the guard | 0 (guard passed) |
| One-liner support (cosine) | min 0.54, median 0.86 |
| Summary-sentence support (cosine) | min 0.52, median 0.83 |
| One-liner length | median 14 words, max 24 |
| Summary sentences | 3–4 (median 4) |
| Tags | 3 per item |
| Paper types | method 59, benchmark/dataset 48, theory 41, application 28, position 22, other 2 |

## Hand check (20 papers)

The worksheet is `audit_worksheet.md`. Papers were read sentence-by-sentence against the abstract.

| id | Paper | Verdict | Issue found |
|---|---|---|---|
| 153494 | DeltaPrompts | pass, minor | Summary sentence 4 cites [7] but the gain is in [8]; type "application" → refined to method |
| 149465 | NRE is hard | pass | — |
| 140028 | Decision-Process Cards | pass | Type "other" for a position paper → track override to position |
| 155810 | POW3R rubric rewards | pass | Type "application" → rule-refined to method |
| 166291 | Min-p reanalysis | pass | — |
| 139278 | HearsayBench | pass | — |
| 148282 | SARL | pass | — |
| 137825 | AI for Her | fix | One-liner was a fragment ("Training 300…"); v2 prompt returns a full sentence |
| 138960 | Benchmark Health Index | pass, minor | Several summary sentences are near-verbatim |
| 138876 | ScrapeGraphAI-100k | fix | One-liner was a noun phrase ("Dataset for…"); v2 prompt fixes this |
| 138893 | MulTaBench | pass | — |
| 156638 | Private posterior sampling | pass | — |
| 157014 | B2T reproduction | pass, minor | Type "application" for a reproducibility study → track override to other |
| 148778 | Positive-only learning | pass | — |
| 148297 | Private mempool | fix | One-liner was a question; v2 returns a declarative claim |
| 149029 | SR-MCR | fix | One-liner started "Introducing…"; v2 returns a full sentence |
| 140002 | Dead Salmons | fix | One-liner was imperative; type "theory" for a position paper; both fixed |
| 140000 | Doubly jagged | pass, minor | One summary sentence is garbled ("risk … varies more than gains"; should be "risk varies more than reward") |
| 139993 | AIs think about themselves | pass | — |
| 137826 | Voice-Native Classroom | pass, minor | "piloted" cites [1] but the pilot is stated in [2] |

**No invented numbers, datasets or results were found** in the 20 hand checks. The number guard
rejected candidates during generation; the audit found no escaped cases.

## Errors found and fixed

1. **Cache id collision.** The six Bridging-the-Future projects appear once per hub with identical
   text, so the cache key collides. The cache hit returned the first row's `id` for its siblings.
   Fixed by re-pointing `id` and `abstract_sha256` to the current row on a cache hit. Caught by the
   sample (60 lines / 46 unique ids before the fix).
2. **One-liner fragments and questions (5/20).** The v1 prompt allowed noun phrases, gerunds,
   imperatives and questions. Prompt v2 requires one complete declarative sentence and rejects
   questions and "Introducing/Training/Dataset…" starts. The five affected ids were re-tested:
   all produced complete declarative sentences.
3. **Paper-type errors (4–5/20).** The 3B model mislabels position papers and reproducibility
   studies. `merge.py` now applies the official track as a prior (Position → position,
   D&B → benchmark/dataset, MLRC → other) and a small abstract rule for method vs application.
4. **Citation granularity (2/20).** A summary sentence occasionally cites a related but not the
   best-supporting sentence. The support guard only requires the cited text to be close, not to be
   the argmax. Documented as a residual issue; the source panel lets a reader check it.
5. **Generic tags.** Tags are often broad ("ai", "llm", "research"). They are not claims and are
   low-risk; the UI treats tags as navigation aids, not facts.

## Coverage and the extractive fallback

The full 9,142-paper model run was not completed in this build. Local GPU throughput on this
machine fell to roughly 5 tokens/second (a 3B model), which implies days of generation and repeated
model-swap stalls. Rather than ship an incomplete or less faithful site:

- **200 papers** have LLM-generated one-liners, summaries, tags and types. These are labelled
  **“AI-generated from the abstract”**.
- **8,942 papers** use a deterministic extractive fallback: the key sentence is the highest TextRank
  sentence (capped at 18 words at a clause boundary), the highlights are 3–4 abstract sentences
  **copied verbatim** with their positions, tags are TF-IDF terms, and the type is rule-based.
  These are labelled **“Extractive from the abstract”**; there is no model text to hallucinate.

The extractive path was spot-checked on 20 random papers: every highlight is an exact substring of
the abstract, and the source positions match. Because it is deterministic and verbatim, it cannot
invent facts; the only risk is that the selected sentences may under-represent the paper.

## Residual risks

- LLM summaries can still over-paraphrase. The support guard is a similarity check, not entailment.
- The 3B model is weaker than the 7B/paid options; the 7B is available via `LLM_MODEL` and the same
  prompt/validation.
- Affiliation normalisation in this build is rules + the curated alias table (6,899 raw strings →
  6,225 canonical institutions). The LLM tail pass (`--min-freq 2`) can be run later; it is cached
  and resumable.
- Theme/topic labels are keyword-based from titles in this build; LLM labels/briefs can replace
  them later.

## How to finish the LLM pass

```bash
LLM_MODEL=qwen2.5:7b-instruct PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --dry-run
LLM_MODEL=qwen2.5:7b-instruct PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --confirm
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.labels --confirm
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.merge
python3 scripts/build_data.py && cd site && npm run build
```

The extractive records are replaced automatically for ids that gain an LLM record.
