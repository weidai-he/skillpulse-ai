# Phase 11.5 · Evidence audit and release notes

**Decision.** Publish expanded descriptive coverage. Preserve federal estimates, prediction artifacts and career evaluations. Withhold new statistical and machine learning work.

[Executive findings](final-research-conclusion.md) · [Evidence classification](research-evidence-matrix.md) · [Full tables](research-distributions.md) · [Dashboard input](research-audit.json)

## Reproduction

Run in PowerShell at the repository root. The calculation opens data/processed/intake.sqlite in SQLite read-only mode. It needs the original screened intake, extraction records, review hash and local private observations. These files stay outside Git. A fresh checkout can inspect the published aggregates and test artifact consistency. A later public feed cannot reproduce the December snapshot.

```powershell
uv sync --locked
uv run --locked python scripts/audit_research.py --check
uv run --locked pytest tests/test_evidence.py
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests scripts/audit_research.py
```

To regenerate the two aggregate files in docs, omit --check. Review the differences before publishing. The script loads the federal, private and combined cohorts, checks distinct posting keys, verifies union membership, compares private decisions with the Phase 11 report and checks the federal snapshot across the regression, ML, retrieval and career artifacts. It recomputes the hybrid mean from individual query metrics and counts passed cases. It reads saved model errors without running training. Percentages in the tables round to one decimal. Growth divides the incremental sample by the original sample. Sector shares divide each sample by 836.

## Corrections and boundaries

- Earlier 22-ad, 25-text, 376-ad, 371-regression and 27-test results describe different populations. The 152 retained pilot ads are already represented in the private selection. There are 836 combined advertisements and 376 federal text records available for extraction.
- The employer directory counts candidate mappings. The retained sample counts employer labels. Neither is a census of U.S. companies. The 16 industrial groups apply only to private observations.
- Distinguish pay field presence from independently verified employer disclosure. The broader explicit-base filter includes missing periods. Do not compare the federal proxy and private explicit base subset. The [salary card](salary-models.md) is scoped to its original release.
- The Research and Methodology page uses a fixed aggregate release served by /api/v1/analytics/evaluations. Dashboard filters do not recompute historical model metrics. The research page labels federal findings and explains missing private labels and the skill inflation hold.
- The developer record of no paid services is consistent with the local workflow. Only the original career benchmark carries a measured external cost field of USD 0. No lifetime spend total is certified.

## Zero-cost acquisition priorities

1. **Obtain permission where the label exists.** Start with the four employers supplying explicit annual base fields, then recruit underrepresented roles, industries and states. Request free employer exports with written permission for local retention, NLP, embeddings, review, aggregate publication and deletion handling. Require a stable posting ID, original text, effective dates, U.S. eligibility, location tier, both USD bounds, pay period and explicit base versus incentive definitions. Keep a rights record per employer. No outreach was sent.
2. **Use structured feeds only within a grant.** [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) describes listed visibility, descriptions and separate compensation components. [Greenhouse](https://developers.greenhouse.io/job-board.html) and [Lever](https://github.com/lever/postings-api) document board interfaces. Review the employer's authorization and provider terms before collecting or storing descriptions. Match by posting ID and tier. Public technical access is insufficient. No direct collection was enabled.
3. **Test text processing on a separate public benchmark.** [Jobs NYC Postings](https://catalog.data.gov/dataset/jobs-nyc-postings) is a free municipal source covering external and internal vacancies. The [NYC Open Data standards](https://opendata.cityofnewyork.us/wp-content/uploads/NYC_OpenData_TechnicalStandardsManual.pdf) describe public reuse. Verify current field definitions and terms, restrict to external announcements, test text completeness and preserve pay frequency. Municipal data cannot fill the private cohort or establish private base pay. [USAJOBS history](https://developer.usajobs.gov/api-reference/get-api-historicjoa) likewise remains federal.
4. **Maintain prospective metadata snapshots.** [Stapply terms](https://www.stapply.ai/terms) exclude employer text from the provider's CC0 dedication. Preserve factual metadata only. Check removal notices and field changes. Record the initial stock separately from subsequent new listings, freeze a common employer panel and version geography, taxonomy and extraction rules. The [historical alternatives review](source-feasibility.md) found no compatible private archive cleared for this workflow.

No new private source was verified to provide all of complete text, research reuse, reliable base salary, U.S. eligibility and comparable historical coverage at zero cost. Keep pending sources disabled. Do not impute text or pay.

## Engineering verification

- Local expanded environment, Python 3.12 and uv. Ran uv lock --check, uv run --no-sync python scripts/audit_research.py --check, uv run --no-sync mypy src tests scripts/audit_research.py and uv run --no-sync pytest -q --tb=short. Aggregate replay matched. mypy passed 71 files. Pytest passed 87 tests, including one new release consistency test. The Phase 11 count of 86 remains historical.
- Frontend npm run lint, npm run typecheck and npm run unit passed with three unit tests. The first build encountered a Windows lock held by the prior local server. After stopping it, npm run build passed. Eight Chrome Playwright workflows passed against the production frontend and local indexed API. The release workflow checks the research heading, base-pay denominator, federal regression scope and sector selection.
- To repeat browser checks, follow [local research setup](phase8.md), set PW_CHANNEL to chrome, SKILLPULSE_WEB_URL to the running frontend origin and PW_PRIVATE_RELEASE to private-v1-2026-12-30, then run npm test inside frontend.
- No paid API, retraining, collection, new scheduled task or cloud deployment. No independent annotation or billing audit. Stop after Phase 11.5.

