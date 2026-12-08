# Site: how to build, enrich and deploy

The explorer is a static Astro site built from `data/papers.json` plus the committed
enrichment output in `data/enriched/`. No server, no runtime API keys, no analytics.

## Quick start (site only, no enrichment)

```bash
python3 scripts/build_data.py          # joins metadata + enrichment -> site data
cd site
npm ci
npm run dev                            # http://localhost:4321
```

Build and preview the static output:

```bash
python3 scripts/build_data.py
cd site && npm run build && npm run preview
```

`python3 scripts/build_data.py` is stdlib-only and works with partial enrichment: papers without
generated text render the original abstract and a “not generated yet” notice.

## Enrichment

Everything runs locally by default. The only heavy dependencies are PyTorch and Transformers, which
this machine already has; the venv uses `--system-site-packages` so it does not reinstall them.

```bash
uv venv --python 3.11 --system-site-packages scripts/enrich/.venv
uv pip install --python scripts/enrich/.venv/bin/python -r scripts/enrich/requirements.txt

# 1. Embeddings (CPU by default; ~10 min), sentences and dedupe
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.embed

# 2. Topics, themes and 2D coordinates
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.cluster --topics 150 --themes 16

# 3. Nearest neighbours
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.neighbours -k 8
```

Generation uses Ollama by default (`qwen2.5:7b-instruct`, or `llama3.2:latest` for speed):

```bash
# 200-paper stratified sample first
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --sample 200

# inspect data/enriched/sample/papers.jsonl + the audit worksheet
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.audit

# affiliations: rules + alias table, model for strings with frequency >= 2
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.affiliations --confirm --min-freq 2

# full run: dry-run first, then --confirm; resumable, cached per abstract hash
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --dry-run
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.papers --confirm

# labels + cited briefs for themes and topics (optional; needs the model)
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.labels --confirm

# deterministic fallback for every paper without LLM output: verbatim highlights,
# TextRank key sentence, TF-IDF tags. No model, nothing invented.
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.extractive

# keyword labels for themes/topics when LLM labels are not available
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.cluster_labels

# join everything into data/enriched/papers.jsonl and validate
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.merge
PYTHONPATH=scripts scripts/enrich/.venv/bin/python -m enrich.validate
```

The current repository build contains **200 LLM-enriched papers** plus **8,942 extractive** papers.
The site labels the two paths separately. Running `enrich.papers` over more papers replaces the
extractive records for those ids on the next `enrich.merge`; the cache makes resumption free.

Then rebuild: `python3 scripts/build_data.py && cd site && npm run build`.

### Provider switch

`scripts/enrich/llm.py` is the only provider file. It reads:

| Variable | Meaning |
|---|---|
| `LLM_PROVIDER` | `ollama` (default), `openai` (any OpenAI-compatible endpoint), `anthropic` |
| `LLM_MODEL` | model id |
| `OLLAMA_HOST` | local endpoint |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL` | OpenAI-compatible providers |
| `ANTHROPIC_API_KEY` | Anthropic native |

Copy `.env.example` to `.env`; `.env` is git-ignored. No keys are needed for the default local path.

### Cost and time controls

`--dry-run` prints the pending item count, token estimate and (for a paid provider) a price estimate.
A **full** run refuses without `--confirm`; samples and `--limit` do not. `--max-spend-usd` aborts a
paid run. Local generation is free but was the bottleneck on this machine: the 3B model began at
~6 s/paper, then GPU throughput fell to ~5 tokens/s and model swaps stalled. The 200-paper sample is
the quality gate; the extractive fallback guarantees full coverage meanwhile. The run is
checkpointed and resumable.

The cache lives in `scripts/enrich/.cache/` (git-ignored) and is keyed by title + abstract + prompt
version + model + schema version. Re-runs only process new or changed papers.

## Deploy

`.github/workflows/pages.yml` builds the data, runs `npm ci`, builds Astro and deploys to GitHub
Pages on every push to `main`. In the repository settings choose **Pages → Source: GitHub Actions**.
`BASE_PATH` and `SITE_URL` are read from repository variables; the default is the project path
`/<repo-name>/`.

`.github/workflows/checks.yml` runs unit tests, the internal link check and a Playwright smoke test.

## Data contracts

| File | Contents |
|---|---|
| `data/enriched/papers.jsonl` | one record per id: one-liner, summary with abstract-sentence indices, tags, type, institutions, neighbours |
| `data/enriched/clusters.json` | themes, topics, labels/descriptions/briefs, per-paper coordinates and assignment |
| `data/enriched/affiliations.json` | canonical institution registry and raw-string mapping |
| `data/enriched/meta.json` | model/revision, seeds, parameters, run counts |
| `data/enriched/AUDIT.md` | 200-paper audit, 20 hand checks, errors and fixes |

The site consumes `site/src/data/*.json` (build-time) and `site/public/data/*.json` (client):
a slim index, a lazy search index, 66 detail shards and precomputed statistics. No single large JSON
is shipped to the browser.

## Limits

- Metadata and abstracts only; no PDFs and no full text.
- `pdf_url` is derived from the OpenReview id and is labelled “link not verified”.
- Session start times are in the source; end times are not. The planner and `.ics` assume a
  90-minute block and say so.
- Generated text can be wrong. Every generated element is labelled and linked to the source abstract.
- Institution normalisation is imperfect; `unknown` is allowed and common in the tail.
- `scripts/build_docs.py` regenerates `README.md`; if you re-run it, re-apply the short “Site”
  section from this file.
