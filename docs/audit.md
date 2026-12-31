# Phase 9 implementation report

**Release status — local demonstration verified. Public deployment on hold.**

## Review and changes

| Area | Finding and action |
|---|---|
| Python and dependencies | One src package, Python 3.12.10 tested with uv 0.11.15. Lock check and isolated default sync succeeded. Retained implicit Excel engines for Polars and httpx2 for Starlette TestClient. No safely removable direct package identified. |
| Schema and API | Alembic 0001–0004 separate normalized demo, intake checkpoints, extraction and career records. Fixed synthetic market routes bypassing the secondary database. Readiness now checks both stores and tests cover a missing secondary schema. Keep the revision guard synchronized with future migrations. |
| Frontend | Added strict ESLint and standalone Playwright mode. Removed an unused import and redundant navigation state update. Scoped compiler exceptions to browser preference hydration and TanStack Table. ESLint 9 is deprecated. Review the React plugin peer range before moving to ESLint 10. |
| Research | Recomputed the local federal study through skillpulse.statistics.study.run. Intake, metadata, disclosure, salary, overlap sensitivity, skills and CPI matched the saved release after excluding the new CPI vintage field. The default remains 2026-12-29. No research results were replaced. |
| NLP, ML and retrieval | Reviewed [evaluation boundaries](evidence.md), split rules, evidence and suppression. Model weights, human gold labels and private data are absent from a fresh clone. No live LLM call, new model selection or independent human evaluation in this audit. |
| Security | Reviewed route allowlists, restricted readers, logging, upload bounds and artifact trust. npm audit reported zero vulnerabilities at run time. No independent penetration test or local image scan. Secrets, model binaries and raw inputs remain excluded from Git. |

## Verification record

- Default isolated environment with uv sync --locked, uv run ruff check ., uv run ruff format --check ., uv run mypy src and uv run pytest. Ruff passed across 103 formatted files, mypy passed across 54 source files, 67 tests passed and eight optional tests skipped.
- Existing expanded environment with uv run --no-sync pytest -q passed 75 tests. For an expanded installation use `uv sync --locked --all-groups` first. This includes heavy optional dependencies. A fresh all-groups installation was not exercised.
- Fresh SQLite migration reached 0004. The fixed-seed initializer returned created=true then created=false. Tests exercise downgrade and upgrade on a disposable database.
- Frontend lint, strict TypeScript, three unit tests and webpack production build passed. The first live development run timed out on the mobile predictor. An attempted second development server hit the Next.js lock. Using the standalone production output resolved the server conflict. All seven workflows passed against the local indexed research API. With a separate seeded SQLite API, three demo checks passed and four research-only cases skipped as intended. Browser checks include automated accessibility on the overview. Full manual accessibility and load testing remain open.

After npm ci, npm run build and Playwright browser installation in frontend, use the following PowerShell commands for an isolated production frontend check. The CI workflow uses the equivalent Linux copy command. Keep ports 8100 and 3100 free.

```powershell
Copy-Item -Recurse -Force .next/static .next/standalone/.next/
$env:PW_STANDALONE = "1"
npm test
```

For seven workflows, use [research setup](phase8.md) and set SKILLPULSE_WEB_URL to the running frontend origin before npm test. This bypasses automatic server startup.

## Release gates

The [workflow](../.github/workflows/verify.yml) defines four jobs. Hosted execution, native PostgreSQL with pgvector, Docker builds, Trivy results and [restore exercises](deployment.md) are pending. Docker was unavailable on the audit host. YAML parsing confirms structure only. No AWS resources were created. Before external use verify native reader privileges, deploy behind authentication, test redaction and rate limits, measure recovery and resolve scan findings. Prioritize independent skill and retrieval labels and a broader licensed sample before broadening claims.

## Portfolio

[Data Scientist](portfolio/resume-data-scientist.md) · [AI Engineer](portfolio/resume-ai-engineer.md) · [Interview preparation](portfolio/interview-preparation.md) · [Case study](portfolio/project-case-study.md)

