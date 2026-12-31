# System architecture

## Phase 11 snapshot boundary

The [private intake](phase11-data-expansion.md) projects factual columns from
Stapply using Polars. The employer registry gates the selected rows. A private
decision callback in the existing ETL transaction writes eligibility evidence,
pay components, content hashes and versions to observations. Daily batch keys
isolate replays. A reviewed reference digest gates access by the cohort loader.
The combined view also checks the immutable federal fingerprint. Descriptive
routes share the release selection. Search, extraction, model training and
published studies do not consume the new observations automatically.

## Current request and release paths

```mermaid
flowchart TD
  Browser --> Next[Next.js allowlisted proxy]
  Next --> API[FastAPI v1]
  API --> Demo[Seeded synthetic tables]
  API --> Cohort[Screened ETL observations and requirement spans]
  API --> Stats[Digest-checked statistical JSON]
  API --> ML[Optional reviewed local model]
  API --> Tools[Typed career tools]
  Tools --> Reader[Restricted career reader]
  Reader --> Index[Career documents and tags]
  Cohort --> Batch[Offline embedding job]
  Batch --> Index
```

Revision 0004 adds the career index. PostgreSQL uses text search and pgvector.
SQLite uses FTS5 and a local comparison path. A separate demo URL redirects
synthetic market requests. Readiness checks both configured database schemas.
Career access, artifact availability and study validity have separate checks.
Filtered dashboard aggregates and reviewed fixed releases have different
denominators. Never reinterpret the latter as a filtered fit.

The original milestones below describe how the schema evolved. Proposed
tables at the end are design notes. Use migrations as the schema authority.

## Phase 1 implementation

The Next.js App Router serves the dashboard. TanStack Query requests five
metrics through a same-origin route handler. The handler forwards an allowlist
of paths to FastAPI using server-only `API_ORIGIN`. Recharts renders the results.
The synthetic market API includes explicit origin metadata.

FastAPI validates inputs with Pydantic. The service manages SQLAlchemy Core
engines per process. Request handlers borrow connections for
queries and release them before returning. PostgreSQL uses psycopg and pool
pre-ping. SQLite is a local fallback with foreign keys enabled. The readiness
probe checks the migration revision, posting table and PostgreSQL vector extension.

Revision 0001 implements the following relationships.

- `data_sources` and `datasets` identify each timestamped `ingestion_runs` row.
  The dataset owns the synthetic flag. A composite foreign key binds each
  posting to its run and source. Source and external ID form a unique pair.
- `job_postings` references `companies`, `occupations` and `us_locations`.
  Each demo posting has one work state or eligible remote state. A check
  constraint limits locations to the 50 states and D.C.
- `skills` has `skill_aliases`. The composite key in `job_skills` prevents
  double counting. Each posting may have one positive annual USD amount
  in `salary_observations`.

The demo uses a dedicated database. All aggregates require the synthetic
flag, exact dataset identifier and geographic verification. The summary
computes the median in memory for this bounded fixture. Move aggregation
into the database before scaling to a large feed.

## Phase 2 intake

Revision 0002 adds an independent staging area. The CLI reads provider pages
or streamed Polars batches, validates structured inputs and records decisions.
`etl_batches` holds immutable snapshot identity, origin, parameters, status and
the next cursor. `etl_observations` contains per-row decisions and duplicate
links. `etl_references` stores versioned wage, index and taxonomy rows.
The dashboard never queries these tables. See the [operator guide](intake.md).

Each page and checkpoint commit together. Run one writer per dataset. PostgreSQL
also takes a transaction advisory lock during page writes. Keep source archives
under the applicable retention policy. Future research publication requires
reviewed coverage, duplicate decisions and a separate frozen release.

## Phase 3 extraction

The [NLP pipeline](nlp.md) connects accepted observations to immutable text
in `requirement_documents`, keyed by observation and document digest.
`requirement_runs` identifies a method and version for a document, tracking
failures and measured runtime. `requirement_mentions` holds evidence offsets,
quotes, normalized values, kinds, categories, priority and nullable confidence.
The API exposes completed synthetic results only. Evaluation and human review
use private files and a separate database for actual announcements.

## Proposed real-data workflow

1. A scheduled ingestion command reads a permitted source and records a collection
   run. Save a source snapshot only where retention rights allow it. Replaying a
   run must be safe after a partial failure.
2. Processing validates location evidence, maps occupations, normalizes USD pay
   and links duplicate ads. NLP attaches skills with supporting text spans.
   Keep ambiguous records in a review queue with a reason code.
3. Publish a versioned snapshot only after coverage and quality checks. Analytics
   and statistics read the same frozen population. ML training uses separate
   time partitions within eligible snapshots.
4. FastAPI exposes filters, aggregates, denominators and snapshot metadata to a
   strict TypeScript Next.js frontend. An optional AI service retrieves approved
   evidence from the selected snapshot. It cannot change official estimates.

Use a single Python package as described in [decision 0001](decisions/0001-python-project.md).

| Package | Planned responsibility |
| --- | --- |
| core | Settings, structured logging and shared identifiers |
| db | SQLAlchemy 2.0 mappings, transactions and PostgreSQL queries |
| ingestion | Source adapters, checkpoints and retry limits |
| processing | Eligibility, normalization, deduplication and quality gates |
| nlp | Skill taxonomy, extraction and evidence spans |
| analytics | Filtered counts and summary tables |
| statistics | Sampling diagnostics, uncertainty and association models |
| ml | Training, evaluation and MLflow experiment records |
| ai | Retrieval, evidence selection and grounded responses |
| api | Request validation, pagination and response contracts |

Keep source access outside API requests. Use Alembic for schema changes.
Restrict writes to ingestion and publication jobs. Log run IDs, counts, durations
and failures as structured fields. Exclude credentials and raw posting text.

## Future schema for research snapshots

Each table has an ID unless a composite key is given. Use UTC timestamps.
Retain historical versions so a changed ad cannot alter a published snapshot.

| Table | Grain and constraints |
| --- | --- |
| sources | One provider with access terms, permitted uses, retention policy and review date |
| collection_runs | One attempt per source, query scope, cursor, start/end times, status, completeness and counts |
| observations | One ad version per run, unique on run ID, source ad ID and content hash. Include URL, collected time, posting date, permitted payload reference and real/demo origin |
| postings | One canonical advertisement cluster with employer identity and first seen time |
| posting_versions | One normalized revision per posting with representative observation, title, occupation ID, eligibility decision, evidence, work mode and rules version |
| version_evidence | Version ID and observation ID pair with match method and review outcome |
| occupations | Internal role key, definition, taxonomy version and optional reviewed SOC crosswalk |
| locations | Version ID and location key with state abbreviation, state FIPS, city and optional metro code and vintage |
| compensation | Version ID, pay basis, lower and upper USD bounds, period and annualization assumptions. Reject reversed ranges |
| skills, skill_mentions | Versioned skill dictionary and distinct evidence spans keyed by posting version, skill, offset and extractor version |
| snapshots, snapshot_members | Frozen run manifest, cutoff, rules and population kind. Unique snapshot and posting pair referencing the selected posting version |
| analysis_runs | Snapshot ID, code revision, parameters, evaluation split and artifact reference |

Enforce posting/version consistency with a composite foreign key. Check origin
across all evidence before publishing. Use separate demo storage and deny the
official publisher access to demo records. Index source identifiers, snapshot
membership, occupation and state. Phase 1 enables pgvector on PostgreSQL.
Defer embedding tables until retrieval evaluation requires them.

See the [data strategy](data-strategy.md) for inclusion rules and the
[methodology](research-methodology.md) for counting and evaluation.
