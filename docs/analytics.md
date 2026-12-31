# Reproducing the posting analysis

The [findings](phase4-findings.md) and [limitations](phase4-limitations.md)
refer to one historical cohort. The remaining U.S. market is outside its scope.

## Run the notebooks

Use Python 3.12 and uv in the repository root. This checkout has a local
research database and cached encoder. Both are excluded from Git. On a fresh
clone, run the [USAJOBS ingestion](intake.md) for series 1560 and January 2024,
then [prepare the federal text and extract rules](nlp.md) in the same database.
The pinned rule version is v1.2/spacy-3.8.21. Provider revisions and retrieval
timestamps can change the snapshot. Preserve the original private database
alongside the analysis outputs to reproduce a historical run exactly.

```powershell
uv sync --locked --group analysis
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --locked --group analysis python scripts/fetch_encoder.py
uv run --locked --group analysis python scripts/run_eda.py
```

The encoder script verifies local digests and downloads the pinned tokenizer
and quantized MiniLM ONNX model only if absent. Inference runs locally on CPU.
The notebook runner uses a temporary kernel tied to the uv interpreter.

1. [Posting coverage](../notebooks/01_posting_coverage.ipynb) writes observed.json,
   coverage.png and mentions.png, including pay and qualification sensitivities.
2. [Relationships](../notebooks/02_relationships.ipynb) verifies the same sample
   hash, then writes clusters.json, network.png and clusters.png.

Executed notebooks and generated outputs go to `reports/phase4/`. Keep them
local because they may include source identifiers. The published figures
in `docs/figures/` are static copies. The case study snapshot is
`f07da402070730bfe0c05be154fb6837a7d8539754a207502a78834a0032c4ed`.
This digest identifies the eligible population before API filters.

## API

Start the API in the same PowerShell session using
`uv run --locked uvicorn skillpulse.api.main:app --no-access-log`.
See [Swagger UI](http://127.0.0.1:8000/docs). All routes accept GET under
`/api/v1/analytics/`. Responses include mode, origin, dataset, snapshot,
collection metadata, active filters, selected posting count and data.

| Suffix | Output |
| --- | --- |
| overview | Coverage, missing fields, month and group counts |
| skills | Posting counts and required, preferred and unspecified tags |
| requirements | Education and duration mentions, structured experience |
| salaries | USD range coverage, endpoint medians and midpoint bands |
| co-occurrence | Counts, Jaccard matrix, network edges and two-way rules |
| occupations, states, metros | Group sizes, skills, requirements and pay |
| seniority, experience, arrangements, sources | Same comparisons by title level, structured years, work mode and provider |

For example, [D.C. pay](http://127.0.0.1:8000/api/v1/analytics/salaries?state=DC)
and [frequent pairs](http://127.0.0.1:8000/api/v1/analytics/co-occurrence?min_count=3)
use the research default. Combine exact occupation names, two-letter state
codes, lowercase seniority, inclusive ISO start and end dates, and arrangement
(onsite, hybrid or remote). Use Unknown to select an unclassified field.
Unsupported values return 422. A missing research dataset returns 404 and an
incomplete intake returns 409. Neither triggers a demo fallback.

Research defaults to dataset federal-jan24 and USAJOBS. Only enable other
permitted file sources by listing their exact file: identifiers in
SKILLPULSE_RESEARCH_SOURCES, comma separated. Check retention and publication
rights first. The analytics engine reads the database selected at startup.
For the [demo overview](http://127.0.0.1:8000/api/v1/analytics/overview?mode=demo)
run the API with the separately seeded Phase 1 database. Explicit mode=demo
uses only synthetic-us-v1. Demo tags have no education or experience evidence.
The existing /api/v1/market endpoints continue to serve demonstration data.

## Counting and analysis choices

- Use completed, verified, accepted observations with no duplicate link.
  Retain the earliest source ID. For jobs sharing employer, city, state,
  occupation, closed pay bounds and work mode within seven days, compare sets
  of five-word sequences. Require at least 40 distinct sequences and flag
  Jaccard of 0.80 or greater. This conservative screen runs before filtering.
- All percentage objects contain count and denominator. Missing fields use
  selected postings. Skill counts and pairs use postings with completed
  extraction, including zero matches. Education and duration mentions also
  require text. Priority and qualification labels can overlap. Structured
  years and title-derived seniority remain distinct from text mentions.
- Salary distributions use closed employer USD ranges, excluding explicit
  total compensation and estimates. Bands are lower-inclusive. Pay results
  need five eligible ranges. Group details require five observations and
  skill details require five analyzed postings. Unknown groups show counts.
  The threshold is a presentation choice, not statistical validation.
- For two skills with counts a and b, joint count j and analyzed count n,
  Jaccard is j/(a+b−j), support j/n, confidence j/a and lift jn/(ab).
  Reverse confidence uses j/b. The default minimum joint count of two
  applies only to rules and edges. Matrix diagonals show posting counts.
- TF-IDF uses English unigrams and bigrams, sublinear term frequencies and
  up to 3,000 features. MiniLM averages normalized sentence or overflow
  chunk vectors, then normalizes the document. Compare K-means with 20
  initializations and hierarchical average linkage with cosine distance.
  Fit in full space. PCA is only a two-dimensional view. Compare labels on
  identical subsamples with adjusted Rand scores, seed 417. Interpret each
  group using terms with the highest within-versus-outside mean weight.
  See the [implementation](../src/skillpulse/analytics/clusters.py).

## Verification

```sh
uv run --locked --group analysis --group transformer pytest -q
uv run --locked --group analysis ruff check .
uv run --locked --group analysis ruff format --check .
uv run --locked --group analysis mypy src tests scripts
```

The API materializes the cohort per request. Profile larger deployments
before serving high-volume sources. No raw text is returned by these routes.
