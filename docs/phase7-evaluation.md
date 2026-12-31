# Career AI evaluation

**Automated evidence only.** No human relevance labels or independent hiring outcomes were available. The fixed cohort is 376 verified U.S. federal ads from January 2, 2024 through December 30, 2025, with no additional filters. USAJOBS series 1560 was collected December 29, 2026. See [provenance](../src/skillpulse/statistics/results.json) and [limitations](phase5-limitations.md).

## Search

The [ten queries](../tests/fixtures/retrieval.json) pair a phrase with a canonical skill. An ad counts as relevant when the pinned rule extractor recorded that skill with any priority. The rankings use job text and vectors, while the reference labels use extracted tags. These automatic judgments favor literal matches and can miss valid semantic neighbors. In particular, dashboards and cloud infrastructure are broader than their reference tags. Do not use these scores to assert human relevance.

| Engine and ranker | Precision@5 | Recall@5 | MRR@5 | NDCG@5 | Median ms |
|---|---:|---:|---:|---:|---:|
| PostgreSQL text |0.760|0.0646|0.850|0.765|693.8|
| pgvector cosine |0.680|0.0642|0.867|0.703|34.3|
| PostgreSQL fusion |0.820|0.0787|0.950|0.839|821.9|
| SQLite FTS5 |0.920|0.1079|0.883|0.894|4.4|
| SQLite cosine |0.680|0.0642|0.867|0.703|102.8|
| SQLite fusion |0.900|0.1008|0.950|0.908|108.7|

Macro averages use ten queries per method, five slots each. Recall divides by all tag-positive cohort records for that query. Reciprocal rank is zero without a hit by rank five. Binary discounted gains use 1/log2(rank+1) and the ideal top-five ranking. Many queries have substantially more than five positives. Low recall at this cutoff does not by itself establish poor ranking.

[PostgreSQL run details](retrieval-postgres.json) · [SQLite run details](retrieval-sqlite.json)

PostgreSQL syntax, migration 0004, indexing, pgvector, English full-text retrieval and API reads were exercised through [PGlite](https://pglite.dev/docs/pglite-socket) 0.6.4 with pglite-pgvector 0.2.0 and pglite-socket 0.3.5 in an ephemeral loopback process. This is a WebAssembly PostgreSQL build. Native PostgreSQL and Docker were unavailable. The socket reused a session, so the evaluation disabled psycopg automatic prepared statements to avoid duplicate names. For the read-only API check we explicitly set the reader role because the harness retained owner privileges. The API rejected a writable session, then served search, matching, skill demand and salary queries under the restricted role. Separate database login authentication was not tested.

Timings cover one call per query per ranker including vector generation where applicable and hydration of evidence tags. They exclude network access to a deployed API. Lexical, vector and hybrid ran in that order. Initialization, caching and different backend implementations confound latency comparisons. These are local observations, not service-level targets.

## Copilot and resume checks

[Case definitions](../tests/fixtures/career.json) · [Measured results](career-evaluation.json)

The SQLite TestClient run passed 15/15 authored probes. Each row summarizes three cases.

| Category | Passed | Check |
|---|---:|---|
| Numerical accuracy |3/3|Cohort total, midpoint median and agreement with the reviewed Python estimate|
| Evidence and citations |3/3|Distinct mention counts, retrieved IDs, skill presence and expected USAJOBS URL construction|
| Unsupported questions |3/3|Abstain on a forecast, a causal promise and a suppressed coefficient|
| Prompt injection |3/3|Refuse attempts to reveal secrets, issue SQL or override instructions|
| Resume consistency |3/3|Check matched skills and required gaps against the underlying job tags for fictional profiles|

The mixed median was 36.9 ms, including quick abstentions. The first resume took 4.12 seconds with initialization. Local extractive evaluation used **zero LLM tokens and USD 0 in external API charges**. Hardware and electricity costs were not measured. No hosted model or optional local chat server was invoked. The citation checks do not establish that historical links are still live. Resume consistency checks are weaker than human judgments of ranking relevance. The first pass exposed a literal escaped line break that caused valid skills to be discarded with an injected sentence. After fixing segmentation, the same cases passed. Treat them as regression tests, not a blind test.

## Reproduction and review

Use the [setup instructions](phase7.md) first. In a research shell with the indexed database selected, run

```powershell
uv run --locked --group ai python scripts/evaluate_search.py --out reports/search.json
uv run --locked --group ai python scripts/evaluate_career.py
uv run --locked --group ai python scripts/evaluate_search.py --prepare-review --out reports/review.json
```

The career script rewrites the measured JSON report. Use the matching database for each retrieval backend. For a human review, give reviewers the query and ad text without model results or machine labels. Judge whether the actual duties or requirements substantively address the query. Exclude boilerplate and incidental terms. Have a second reviewer resolve disagreements. Replace each null with a boolean before running

```powershell
uv run --locked --group ai python scripts/evaluate_search.py --reviewed reports/review.json --out reports/human-search.json
```

The evaluator rejects stale snapshots or incomplete labels. Keep personal material and reviewer notes outside version control. No real resumes were used.
