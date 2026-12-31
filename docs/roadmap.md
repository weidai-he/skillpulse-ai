# Implementation roadmap

## Phase 0 — Architecture and uv setup (complete)

The initial structure uses one Python distribution, `skillpulse-ai`, with the import
package `skillpulse`. A single lockfile keeps the shared environment reproducible.
Separate packages can follow if components need independent releases.

Acceptance requires a project-local Git root, Python 3.12, locked uv sync,
passing Ruff lint and format checks, strict mypy, package import and settings
tests, and documented architecture, source policy and evaluation plans.
The frontend, database and model directories are reserved for later work.

## Phase 1 — Full-stack infrastructure (implemented)

The revised Phase 1 scope covers the synthetic dashboard, versioned FastAPI
endpoints, database migrations, repeatable seeding and Compose services.
Acceptance checks cover API totals, invalid geography, isolation, migrations,
desktop and mobile rendering, failure recovery and a production frontend build.
Live Docker Compose verification remains pending on a Docker-capable host.

## Phase 2 — U.S. labor market data engineering (implemented)

The [intake guide](intake.md) records scope and verification. A live USAJOBS
window replayed without adding observations. O*NET and CPI were loaded as
references. Tests cover interrupted pagination, rollback, input validation,
geography, compensation, classification, duplicate links and origin separation.
Adzuna credentials and an accessible OEWS release remain outstanding for
live verification. PostgreSQL migration SQL was generated offline for 0002.
The Phase 1 dashboard remains synthetic.

## Phase 3 — Requirement extraction (implemented, evaluation limited)

Revision 0003 stores documents, versioned runs and evidence. Local rules ran
on 16 synthetic examples and 25 accepted USAJOBS announcements. The
[evaluation report](nlp-evaluation.md) records measurements and known errors.
The [review workflow](annotation.md) is ready. Human annotations, broader
real provider coverage and approved model runs remain outstanding. The
transformer and LLM integrations have fixture coverage only. No model was
fine-tuned.

## Phase 4 — Exploratory data analysis (implemented)

The [case study](phase4-findings.md) covers one federal source, one role
and one month. The [analytics workflow](analytics.md) reproduces descriptive
metrics, denominator checks, overlap and employer sensitivity, pair rules,
and 12 cluster fits with subsampling stability. Research endpoints exclude
synthetic batches. The [limitations report](phase4-limitations.md) identifies
unavailable comparisons. Broader market coverage is still pending.

## Phase 5 — Observational research

Delivered [reproducible analyses](phase5.md), checked aggregate endpoints,
model diagnostics and a CPI comparison. The salary model covers 371 ads.
Skill inflation inference remains withheld pending comparable validated
requirements and seniority data. A salary transparency comparison requires
observable paid nondisclosure and verified policy exposure.

## Phase 6 — Salary prediction and explainability

Implemented seven pipelines, grouped temporal evaluation, local experiment
tracking, SHAP and a guarded endpoint. The [evaluation](phase6.md) and
[model cards](salary-models.md) document the release hold. No eligible
base salary labels were available. The unknown-basis research proxy has
only 27 holdout rows and no validated interval.

## Phase 7 — Career intelligence

Delivered [semantic search, resume comparison and grounded tools](phase7.md).
Verified cache reuse, restricted reads, typed queries, attribution and
abstention with [automated evaluations](phase7-evaluation.md). Human relevance
review, native PostgreSQL deployment and live optional chat providers remain
unverified.

## Phase 8 — Professional frontend and interactive analytics

Delivered the [eleven-page workspace](phase8.md), mode isolation, shared filters,
research reports, model and career forms, and responsive browser tests.
Data-dependent comparisons are withheld when coverage is missing.
Automated accessibility checks cover the overview. Broader manual review,
deployment monitoring, recovery and rollback exercises remain future work.

## Phase 9 — Reproducibility, deployment preparation and portfolio

Added [verification workflows](../.github/workflows/verify.yml), isolated
browser checks, secondary database readiness, CPI vintage selection,
[research evidence](evidence.md), [career materials](portfolio/project-case-study.md)
and a [deployment runbook](deployment.md). See the [audit](audit.md) for
measured checks and remaining release gates. Native Compose, hosted CI,
restore drills and public deployment remain unverified.

## Phase 11 — Zero-cost private employer expansion

[Reviewed snapshot and Windows instructions](phase11-data-expansion.md).
149 enabled mappings, 1,177 intake decisions and 460 retained private ads.
The combined view contains 836 ads. The first 1,000 private-ad goal remains
open. Same-vintage replay preserved the digest. Ruff, formatting and mypy
passed. The expanded environment passed 86 Python tests. Frontend lint,
TypeScript, three unit tests, the production build and eight Playwright
workflows passed. Direct board API tests were offline fixtures. No approved
archive of comparable historical private observations or independent pay
verification is available.

## Phase 11.5 — Research conclusions and evidence audit

Reconciled 836 observations, refreshed [conclusions](final-research-conclusion.md)
and portfolio claims, and added a read-only reproduction script and research
page coverage. [Verification](phase11.5-research-update.md) passed 87 Python
tests, three frontend unit tests and eight browser workflows. Private text
rights, base-label diversity and historical comparability remain open.
No retraining was performed.

## Phase 11.6 — Research publication

The [article](publication/article.md) connects the 836-ad descriptive release
to its [supporting evidence](publication/evidence-register.md), keeping the
federal experiments separate. The [offline edition](publication/article.html)
embeds nine figures and their data tables. See [reproduction](publication/references.md)
for local generation. Medium and LinkedIn files are unpublished drafts.
The editorial revision adds a known-state comparison to the article and evidence register and revises the accompanying publication drafts.

Stop after Phase 11.6. No external distribution or model retraining.

For every phase, run the relevant tests, lint and type checks, fix failures,
record limitations and update this roadmap and the affected documentation.
