# SkillPulse AI

**Research article by David** · [Mapping the U.S. Data Science and AI Labor Market](docs/publication/article.md)

Open [the standalone HTML edition](docs/publication/article.html) locally for embedded figures, accessible data tables and evidence notes. See [the publication register](docs/publication/evidence-register.md) for claim-level sources.

Explore U.S. data and AI advertisements, advertised pay and skill requirements.
The original federal research release remains the default. The [Phase 11
snapshot](docs/phase11-data-expansion.md) adds 460 private-sector listings
from 105 employers through Stapply's Greenhouse and Lever metadata partitions.
Choose **More filters → Dataset version** on a populated local installation.
The combined view contains 836 observed ads. No private descriptions were
retained. All statistical, NLP and predictive findings below retain their
original federal or pilot scope. A separate demonstration covers eight roles.

[Run locally](#start-the-demonstration-locally-without-docker) · [Study evidence](docs/evidence.md) · [Deployment runbook](docs/deployment.md) · [Case study](docs/portfolio/project-case-study.md) · [Audit](docs/audit.md)

## Business problem

**What changed after the expansion?** The sample grew by 460/376 (122.3%).
Of the 460 private ads across 16 industry groups, 204 include USD pay fields,
111 have annualizable two-sided ranges and 109 provide a single usable
midpoint. Only 21 have explicit high-confidence annual base ranges, from four
employers. The federal models remain unchanged. No sector pay gap is estimated.

[Final conclusions](docs/final-research-conclusion.md) · [Distributions](docs/research-distributions.md) · [Evidence matrix](docs/research-evidence-matrix.md) · [Reproduction and acquisition plan](docs/phase11.5-research-update.md)

A job seeker sees Python in an announcement. Is it required, mentioned in a
qualification template, or associated with a different advertised salary range?
SkillPulse connects each question to the evidence that can answer it. The
geographic boundary is the 50 states, DC and explicitly U.S.-eligible remote
jobs. Coverage varies by source. The main sample is historical federal hiring.

| Question | Measured result | Interpretation |
|---|---|---|
| What survived screening? | 376 of 878 USAJOBS intake decisions | Eight quarters of series 1560, 2024–25 |
| Was Python associated with higher advertised pay? | −6.86% adjusted estimate, 95% CI −16.51% to +3.90%, n = 371 | Inconclusive observational contrast |
| How well did federal prediction transfer? | XGBoost MAE USD 24,179 vs median USD 25,261 on 27 test ads across seven candidates | Weak midpoint proxy, unknown pay basis |
| Can we measure skill extraction accuracy? | 25 federal texts processed with zero execution errors | Gold labels pending |
| Can hybrid retrieval find relevant postings? | NDCG@5 of 0.839 across ten automated federal queries in PGlite | Tag agreement only, human review pending |
| Did the local copilot meet its authored checks? | 15/15 automated probes passed on the federal index | Human review and hosted generation remain unverified |

## Architecture and stack

```mermaid
flowchart LR
  Web[Next.js · React · TypeScript] --> Proxy[Same-origin routes] --> API[FastAPI · Pydantic]
  API --> DB[(PostgreSQL + pgvector or local SQLite)]
  ETL[Polars intake] --> DB
  DB --> NLP[spaCy extraction] --> DB
  DB --> Study[Statsmodels · scikit-learn · XGBoost] --> Releases[Aggregate reports and reviewed artifacts]
  Releases --> API
  API --> Career[Text and vector search · evidence tools]
  Career --> DB
```

SQLAlchemy and Alembic manage persistence. Tailwind, shadcn/ui, TanStack
Query and Table, and Recharts power the workspace. See the [system boundaries](docs/architecture.md).
The local demo needs no paid provider. Keep it on loopback. External text
processing is opt-in, resumes are transient, and the public deployment
gates in the [runbook](docs/deployment.md) remain open.

## Phase 8 interactive workspace

[Run the eleven-page frontend](docs/phase8.md) with Next.js, FastAPI, TanStack
Query and Table, Recharts and a U.S. map. Research is the default. A fresh
clone with only the demo seed should open [synthetic mode](http://127.0.0.1:3000/?mode=demo).

![Research dashboard in Chrome](docs/figures/web-overview.png)

[Mobile](docs/figures/web-mobile.png) · [Dark mode](docs/figures/web-dark.png) · [Skills](docs/figures/web-skills.png) · [Predictor](docs/figures/web-predictor.png)

## Phase 7 career intelligence

[Run the career API](docs/phase7.md) to search 376 historical USAJOBS postings,
compare a resume locally and ask bounded evidence questions. The [evaluation](docs/phase7-evaluation.md)
compares full-text, vector and hybrid retrieval using automated reference tags.
Human relevance review remains pending.

## Phase 6 salary prediction

The [evaluation](docs/phase6.md) compares seven models on a temporal holdout
and includes SHAP explanations. The federal ranges have unknown compensation
basis. Base-pay prediction remains unavailable. The [model cards](docs/salary-models.md)
explain the separate research proxy, local MLflow tracking and opt-in API.

## Phase 5 statistical study

The [federal research report](docs/phase5.md) examines 376 screened 2024–2025
USAJOBS ads. No adjusted skill test met the 5% false discovery rate threshold.
See the [coefficient plot](docs/figures/coefficients.png), [regression table](docs/regression.csv)
and [limitations](docs/phase5-limitations.md). The read-only research release
at `/api/v1/statistics` is separate from the demonstration dashboard.

## Phase 4 research case study

[Findings and figures](docs/phase4-findings.md) cover 22 retained January 2024
USAJOBS Data Scientist announcements. A common degree list appears in all 22.
Only six still mention statistics outside that phrase. Read the
[limitations](docs/phase4-limitations.md) before interpreting the counts.

See [analytics setup and API](docs/analytics.md) for the two executable
notebooks, snapshot checks and separate research and demonstration modes.

## Phase 3 skill and requirement extraction

The [NLP guide](docs/nlp.md) covers offline rules, optional local Transformers,
an opt-in structured LLM provider, incremental extraction and read-only APIs.
The [evaluation report](docs/nlp-evaluation.md) separates synthetic development
scores from real-text timings. [Independent annotation](docs/annotation.md)
is pending.

## Phase 2 data engineering

The [intake guide](docs/intake.md) covers private USAJOBS history, Adzuna,
CSV and Parquet ingestion, O*NET, BLS references, source rights, quality
reports and replay. Keep research inputs separate from the synthetic database.
Upgrade existing installations with `uv run --locked alembic upgrade head`.
Validate the included synthetic fixture without writing to a database.

```sh
uv run --locked python -m skillpulse.ingestion validate --dataset checks --origin synthetic --path tests/fixtures/synthetic.csv
```

## Start the demonstration locally without Docker

Use uv, Python 3.12 and Node.js 24 with npm. From the repository root, run
the following in one terminal. The default local database is SQLite.

```sh
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.db.seed
uv run --locked uvicorn skillpulse.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal from the repository root, start Next.js.

```sh
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open [Market Overview](http://127.0.0.1:3000/?mode=demo) or [Swagger UI](http://127.0.0.1:8000/docs).
Stop each process with Ctrl+C. In PowerShell, use `npm.cmd` if script execution is restricted.

## Start PostgreSQL and pgvector with Compose

Install Docker with Compose v2. In the project root, create a local `.env`
from `.env.example` if one does not already exist. Set `POSTGRES_PASSWORD`
to a unique random value using only letters and digits. Keep it out of Git.
Stop any local services on ports 8000 and 3000 before starting Compose.

```sh
docker compose up --build --wait
docker compose exec db psql -U skillpulse -d skillpulse -c "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
```

Compose starts PostgreSQL 16 on the private network. The backend migrates
and seeds before serving, and the frontend waits for readiness. Use the same
browser URLs as above. To repeat the steps manually on the running stack
or stop it while keeping the database volume, use the following commands.

```sh
docker compose exec backend uv run --no-sync alembic upgrade head
docker compose exec backend uv run --no-sync python -m skillpulse.db.seed
docker compose down
```

Use only a dedicated demo database. The generator writes one transaction
for `synthetic-us-v1` and skips subsequent runs. The fixed seed is 202612.
The ingestion timestamp records execution time. All posting attributes are
simulated for calendar year 2026. Remote postings have a single simulated
eligible U.S. state. The generator covers eight occupations in every state
and Washington, D.C. Sampling weights and pay assumptions are illustrative.

## API

Use GET under `/api/v1`. The OpenAPI schema is available at `/openapi.json`.
All market routes accept an optional two-letter `state` such as `DC`.

| Path | Response |
| --- | --- |
| `/health` | Process liveness |
| `/ready` | Database schema and extension readiness |
| `/market/summary` | Postings, companies, remote count, median annual USD and monthly counts |
| `/market/occupations` | Posting counts by primary role |
| `/market/states` | Posting counts by state or D.C. |
| `/market/salaries` | Annual USD counts in $25,000 bands with inclusive lower bounds |
| `/market/skills` | Posting counts per skill, with optional `limit` from 1 to 50 |

The workspace uses the [analytics and research endpoints](docs/phase8.md).
Skill shares use selected analyzed postings. A posting can mention multiple skills.

## Development checks

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest
```

Alternatively use `make sync` and `make check`. For the frontend, run
these commands in `frontend/` after installing dependencies.

```sh
npm run lint
npm run typecheck
npm run unit
npm run build
npx playwright install chromium
npm test
```

With Edge already installed, PowerShell users may skip the Chromium download
and set `$env:PW_CHANNEL = "msedge"` before `npm.cmd test`. Playwright starts
its own servers on ports 8100 and 3100 with a separate `smoke.sqlite` file.

## Configuration

Call `skillpulse.core.config.load_settings()` at startup. It reads the process
environment on each call and returns immutable settings. Environment and log
level ignore case and surrounding whitespace. Unknown values raise `ValueError`.

| Variable | Default | Allowed values |
| --- | --- | --- |
| `SKILLPULSE_ENV` | development | development, test, production |
| `SKILLPULSE_LOG_LEVEL` | INFO | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `SKILLPULSE_DATABASE_URL` | sqlite:///skillpulse.sqlite | sqlite or postgresql+psycopg URL |
| `API_ORIGIN` | http://127.0.0.1:8000 | Server-side Next.js backend origin |

To try the example, run the following command. For local overrides, copy
`.env.example` to `.env` and change the file argument. The module does not
read files implicitly. Keep credentials out of the example and Git.

```sh
uv run --locked --env-file .env.example python -c "from skillpulse.core.config import load_settings; print(load_settings())"
```

## Repository layout

- `src/skillpulse/` holds the Python package. `frontend/` holds the Next.js application.
- `migrations/` contains Alembic revisions. `compose.yaml` defines the local stack.
- `notebooks/` and `scripts/` are for exploration and repeatable tasks.
- `data/raw/` and `data/processed/` are for real observations. Keep synthetic examples in `data/demo/` and exclude them from research results.
- Generated data, models, and reports are ignored by Git by default.

## Design and development

Read the [project instructions](AGENTS.md) and [roadmap](docs/roadmap.md)
before starting a phase. The [architecture](docs/architecture.md) describes
the schema and service boundaries. The [data strategy](docs/data-strategy.md)
defines coverage and eligibility. The [research methodology](docs/research-methodology.md)
defines the planned analyses and evaluation criteria.
