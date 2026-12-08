# NeurIPS 2026 papers

Metadata for every paper in the NeurIPS 2026 programme (poster sessions are listed for Sydney, Atlanta and Paris), gathered from neurips.cc on **2026-12-07**. Metadata only: **no PDFs are stored here.** See [LICENSE](LICENSE).

- **9,142** entries in the official paper list. Of these, **8,994** are accepted conference papers (Main Track + Datasets & Benchmarks + Position Papers). The rest are programme entries that are not regular conference submissions: journal-to-conference, Bridging the Future, and MLRC posters. They are labelled in the `track` column and listed separately below.
- Workshop papers are **not** included.

## Counts by track and presentation type

| Track | Total | Oral | Spotlight | Poster |
|---|---|---|---|---|
| Main Track | 7,889 | 113 | 291 | 7485 |
| Datasets & Benchmarks | 968 | 15 | 32 | 921 |
| Position Papers | 137 | 5 | 11 | 121 |
| Journal-to-Conference Track | 87 | 0 | 0 | 87 |
| Bridging the Future | 36 | 0 | 0 | 36 |
| ML Reproducibility Challenge | 16 | 0 | 0 | 16 |
| (not in schedule feed) | 9 | 0 | 0 | 0 |
| **All** | **9,142** | 133 | 334 | 8666 |

Presentation type comes from the official decision label (`Accept (oral)`, `Accept (spotlight)`, `Accept (poster)`; position papers with a bare `Accept` are shown as posters since they appear as poster events). Journal-track, Bridging the Future and MLRC entries have no decision label and are poster events. 9 entries are in the official download but missing from the schedule feed, so their track/type are blank.

Orals (133) and spotlights (334): see [orals.md](orals.md).

## Primary areas

Top-level categories:

| Category | Papers |
|---|---|
| Applications | 1,807 |
| Computer Vision | 1,663 |
| Deep Learning | 1,262 |
| Social Aspects | 887 |
| General Machine Learning | 686 |
| Unspecified | 631 |
| Reinforcement Learning | 627 |
| Theory | 577 |
| Optimization | 510 |
| Data-centric AI | 269 |
| Probabilistic Methods | 223 |

Top 20 primary areas (all areas are linked below):

| Primary area | Papers |
|---|---|
| [Unspecified](papers/unspecified.md) | 631 |
| [Computer Vision->Vision Models & Multimodal](papers/computer-vision-vision-models-and-multimodal.md) | 627 |
| [Computer Vision->Image and Video Generation](papers/computer-vision-image-and-video-generation.md) | 453 |
| [Applications->Language, Speech and Dialog](papers/applications-language-speech-and-dialog.md) | 370 |
| [Deep Learning->Generative Models and Autoencoders](papers/deep-learning-generative-models-and-autoencoders.md) | 342 |
| [Applications->Robotics](papers/applications-robotics.md) | 296 |
| [Social Aspects->Trustworthy Machine Learning](papers/social-aspects-trustworthy-machine-learning.md) | 280 |
| [Theory->Learning Theory](papers/theory-learning-theory.md) | 280 |
| [General Machine Learning->Representation Learning](papers/general-machine-learning-representation-learning.md) | 245 |
| [Deep Learning->Algorithms](papers/deep-learning-algorithms.md) | 242 |
| [Social Aspects->Accountability, Transparency and Interpretability](papers/social-aspects-accountability-transparency-and-interpretability.md) | 236 |
| [Computer Vision->3D Rendering & Reconstruction](papers/computer-vision-3d-rendering-and-reconstruction.md) | 228 |
| [Reinforcement Learning->Deep RL](papers/reinforcement-learning-deep-rl.md) | 224 |
| [Applications->Neuroscience, Cognitive Science](papers/applications-neuroscience-cognitive-science.md) | 215 |
| [Social Aspects->Fairness, Equity, Justice and Safety](papers/social-aspects-fairness-equity-justice-and-safety.md) | 209 |
| [Data-centric AI->Data-centric AI methods and tools](papers/data-centric-ai-data-centric-ai-methods-and-tools.md) | 206 |
| [Reinforcement Learning->Everything Else](papers/reinforcement-learning-everything-else.md) | 204 |
| [General Machine Learning->Everything Else](papers/general-machine-learning-everything-else.md) | 197 |
| [Applications->Health](papers/applications-health.md) | 164 |
| [Applications->Physics](papers/applications-physics.md) | 162 |

## Site

A static explorer built from this metadata: a conference map, 9,142 paper pages, themes and topics,
client-side search, a triage deck and a poster-walk planner. Every summary sentence is labelled and
traceable to the abstract: 200 papers use a local LLM (“AI-generated”); the rest use verbatim
extractive highlights (“Extractive from the abstract”). Nothing is invented.

- Build and deploy: see [SITE.md](SITE.md).
- Local preview: `python3 scripts/build_data.py && cd site && npm ci && npm run dev`.
- Enrichment (local models, cached and resumable): `scripts/enrich/`; outputs in `data/enriched/`.
- Deploy: `.github/workflows/pages.yml` (GitHub Pages, built by Actions).

Note: `scripts/build_docs.py` regenerates this README. If you re-run it, re-apply this section; the
canonical instructions live in [SITE.md](SITE.md).

## Data

- [`data/papers.csv`](data/papers.csv) and [`data/papers.json`](data/papers.json): all 9,142 entries.
- Fields: `id` (neurips.cc event id), `title`, `authors`, `affiliations` (same order as authors), `track`, `presentation_type`, `decision`, `primary_area`, `keywords`, `openreview_url`, `pdf_url`, `neurips_url`, `oral_url`, `project_url`, `poster_session`, `poster_start`, `oral_session`, `abstract`.
- Nothing is invented: unknown fields are blank.

### Known gaps (2026-12-07)

- Abstracts missing: **0**.
- Primary area missing: **631** (blank on neurips.cc; shown under "Unspecified"). Keywords are empty for all entries (neurips.cc does not publish them).
- OpenReview URL missing: **148** (journal-track, Bridging the Future, MLRC entries and 9 entries missing from the feed). The title then links to the neurips.cc page.
- `pdf_url` is derived from the OpenReview forum id (`https://openreview.net/pdf?id=<id>`), the standard OpenReview pattern. It was not individually verified because OpenReview blocks anonymous automated requests; the neurips.cc feed itself provides no PDF links.
- Affiliations are as entered by authors on neurips.cc.
- The conference is still ongoing/upcoming, so entries can change; re-run the scripts to refresh.

## How the data was gathered

1. Official export from <https://neurips.cc/Downloads/2026> (JSON, posters): title, authors + affiliations, abstract, page URL.
2. The schedule feed behind the official paper list, `https://neurips.cc/static/virtual/data/neurips-2026-orals-posters.json` (2026-12-07: 9,275 rows = 9,142 poster events + 133 oral events): track, decision, primary area, OpenReview forum URL, session, project URL. Oral events are matched to their poster entry via the OpenReview forum id, so each paper appears once. Note neurips.cc's `robots.txt` disallows `/static`; this is a single file download, but keep it in mind when re-running.
3. For the 9 entries in (1) that the feed lacks, author names were read from their neurips.cc page.
4. OpenReview's API was tried first but returns a bot challenge (HTTP 403) to anonymous clients, so it is not used.

Cross-check: the Downloads page reports 9,276 events (it counts all event types on that page); the export contains 9,142 poster entries, and the schedule feed contains 9,275 rows, with 133 oral events duplicating poster entries.

Reproduce: `python3 scripts/fetch.py && python3 scripts/build_docs.py` (stdlib only; ~1 minute).

## All primary areas

| Primary area | Papers |
|---|---|
| [Unspecified](papers/unspecified.md) | 631 |
| [Computer Vision->Vision Models & Multimodal](papers/computer-vision-vision-models-and-multimodal.md) | 627 |
| [Computer Vision->Image and Video Generation](papers/computer-vision-image-and-video-generation.md) | 453 |
| [Applications->Language, Speech and Dialog](papers/applications-language-speech-and-dialog.md) | 370 |
| [Deep Learning->Generative Models and Autoencoders](papers/deep-learning-generative-models-and-autoencoders.md) | 342 |
| [Applications->Robotics](papers/applications-robotics.md) | 296 |
| [Social Aspects->Trustworthy Machine Learning](papers/social-aspects-trustworthy-machine-learning.md) | 280 |
| [Theory->Learning Theory](papers/theory-learning-theory.md) | 280 |
| [General Machine Learning->Representation Learning](papers/general-machine-learning-representation-learning.md) | 245 |
| [Deep Learning->Algorithms](papers/deep-learning-algorithms.md) | 242 |
| [Social Aspects->Accountability, Transparency and Interpretability](papers/social-aspects-accountability-transparency-and-interpretability.md) | 236 |
| [Computer Vision->3D Rendering & Reconstruction](papers/computer-vision-3d-rendering-and-reconstruction.md) | 228 |
| [Reinforcement Learning->Deep RL](papers/reinforcement-learning-deep-rl.md) | 224 |
| [Applications->Neuroscience, Cognitive Science](papers/applications-neuroscience-cognitive-science.md) | 215 |
| [Social Aspects->Fairness, Equity, Justice and Safety](papers/social-aspects-fairness-equity-justice-and-safety.md) | 209 |
| [Data-centric AI->Data-centric AI methods and tools](papers/data-centric-ai-data-centric-ai-methods-and-tools.md) | 206 |
| [Reinforcement Learning->Everything Else](papers/reinforcement-learning-everything-else.md) | 204 |
| [General Machine Learning->Everything Else](papers/general-machine-learning-everything-else.md) | 197 |
| [Applications->Health](papers/applications-health.md) | 164 |
| [Applications->Physics](papers/applications-physics.md) | 162 |
| [Applications->Time Series](papers/applications-time-series.md) | 152 |
| [General Machine Learning->Transfer, Multitask and Meta-learning](papers/general-machine-learning-transfer-multitask-and-meta-learning.md) | 152 |
| [Deep Learning->Everything Else](papers/deep-learning-everything-else.md) | 149 |
| [Deep Learning->Theory](papers/deep-learning-theory.md) | 148 |
| [Deep Learning->Graph Neural Networks](papers/deep-learning-graph-neural-networks.md) | 147 |
| [Reinforcement Learning->Multi-agent](papers/reinforcement-learning-multi-agent.md) | 144 |
| [Computer Vision->Everything Else](papers/computer-vision-everything-else.md) | 143 |
| [Deep Learning->Attention Mechanisms](papers/deep-learning-attention-mechanisms.md) | 143 |
| [Applications->Chemistry and Drug Discovery](papers/applications-chemistry-and-drug-discovery.md) | 142 |
| [Computer Vision->Classification and Understanding](papers/computer-vision-classification-and-understanding.md) | 132 |
| [Applications->Everything Else](papers/applications-everything-else.md) | 125 |
| [Optimization](papers/optimization.md) | 105 |
| [Applications->Genetics, Cell Biology, etc](papers/applications-genetics-cell-biology-etc.md) | 101 |
| [Social Aspects->Privacy-preserving Statistics and Machine Learning](papers/social-aspects-privacy-preserving-statistics-and-machine-learning.md) | 101 |
| [Theory->Reinforcement Learning and Planning](papers/theory-reinforcement-learning-and-planning.md) | 101 |
| [Optimization->Large Scale, Parallel and Distributed](papers/optimization-large-scale-parallel-and-distributed.md) | 98 |
| [Theory->Everything Else](papers/theory-everything-else.md) | 94 |
| [General Machine Learning->Causality](papers/general-machine-learning-causality.md) | 92 |
| [Deep Learning->Robustness](papers/deep-learning-robustness.md) | 91 |
| [Optimization->Neural Network Optimization](papers/optimization-neural-network-optimization.md) | 87 |
| [Probabilistic Methods](papers/probabilistic-methods.md) | 83 |
| [Computer Vision->Segmentation](papers/computer-vision-segmentation.md) | 80 |
| [Theory->Game Theory](papers/theory-game-theory.md) | 74 |
| [Optimization->Stochastic & Convex Optimization](papers/optimization-stochastic-and-convex-optimization.md) | 60 |
| [Applications](papers/applications.md) | 57 |
| [Probabilistic Methods->Bayesian Models and Methods](papers/probabilistic-methods-bayesian-models-and-methods.md) | 55 |
| [Reinforcement Learning->Batch Offline](papers/reinforcement-learning-batch-offline.md) | 55 |
| [Data-centric AI->Everything Else](papers/data-centric-ai-everything-else.md) | 50 |
| [Optimization->Discrete Optimization](papers/optimization-discrete-optimization.md) | 50 |
| [Optimization->Optimization and Learning under Uncertainty](papers/optimization-optimization-and-learning-under-uncertainty.md) | 48 |
| [Social Aspects](papers/social-aspects.md) | 44 |
| [Probabilistic Methods->Monte Carlo and Sampling Methods](papers/probabilistic-methods-monte-carlo-and-sampling-methods.md) | 43 |
| [Optimization->Bayesian & Black-box Optimization](papers/optimization-bayesian-and-black-box-optimization.md) | 40 |
| [Probabilistic Methods->Everything Else](papers/probabilistic-methods-everything-else.md) | 28 |
| [Theory->Domain Adaptation and Transfer Learning](papers/theory-domain-adaptation-and-transfer-learning.md) | 28 |
| [Applications->Climate](papers/applications-climate.md) | 23 |
| [Optimization->Everything Else](papers/optimization-everything-else.md) | 22 |
| [Social Aspects->Everything Else](papers/social-aspects-everything-else.md) | 17 |
| [Probabilistic Methods->Gaussian Processes](papers/probabilistic-methods-gaussian-processes.md) | 14 |
| [Data-centric AI->Data augmentation](papers/data-centric-ai-data-augmentation.md) | 13 |
