# Federal data science postings in 2024 and 2025

**None of eight skill associations met the 5% false discovery rate threshold.**
This study examines advertised ranges in one federal series. It cannot establish the return to learning a skill or changes in national demand.

[Regression table](regression.csv) · [Robustness checks](phase5-robustness.md) · [Selection and limitations](phase5-limitations.md) · [Aggregate release](../src/skillpulse/statistics/results.json)

## Sample

We retrieved eight calendar quarters of [USAJOBS historical announcements](https://developer.usajobs.gov/api-reference/get-api-historicjoa) for series 1560 and linked announcement text. The separate dataset `federal-1560-2024-25` avoids pooling the overlapping Phase 4 pilot. Of 878 intake decisions, 293 were geographically ambiguous, 13 international, 153 outside the title scope, six invalid and four duplicates. Of 409 accepted records, 33 more failed the [Phase 4 overlap screen](../src/skillpulse/analytics/cohort.py). The unit is an observed verified U.S. advertisement. Batch timestamps, parameter hashes, extraction version and cohort fingerprint accompany the results.

## A. Adjusted salary associations

Of 376 retained ads, 373 were classified as Data Scientist. Restriction to this role and one source holds occupation and source fixed. Two unpaid postings leave 371 for Statsmodels OLS. The outcome is the natural log of the midpoint of positive, two-sided, employer-advertised annual USD ranges. Compensation basis is uncertain. We exclude known total compensation. No salary was imputed.

The design includes an intercept, calendar half-year and geography indicators (DC, Maryland, Virginia, remainder), indicators for degree and duration mentions, log cleaned word count and simultaneous binary skill mentions. The reference categories are 2024 H1, DC and no respective mention. Mentions include preferred and unspecified tags. They do not establish applicant proficiency. Statistical modeling combines regression, Bayesian inference, experimental design and hypothesis testing. LLM engineering pools its taxonomy category. RAG is a separate retrieval-augmented generation tag.

For each skill we test a zero coefficient against a two-sided alternative. Transform both the coefficient and each confidence limit using `100 × (exp(value) − 1)`. This measures conditional geometric midpoint differences relative to ads without that mention. Intervals are pointwise. Benjamini–Hochberg adjustment covers the eight estimable skill tests, excluding controls. Dependence across skills can affect error control. This exploratory analysis was not preregistered.

![Conditional percentage associations with pointwise intervals](figures/coefficients.png)

For example, 138 of 371 ads mentioned machine learning. The adjusted association was +5.78% (95% interval +0.09% to +11.80%, raw p = 0.0466, adjusted p = 0.1864). The smallest adjusted p was 0.0915 for data visualization. Estimates remain compatible with substantial uncertainty.

## B. Required skill tags

The same rules and taxonomy (v1.2, spaCy 3.8.21) processed both years. Count each canonical skill with a required tag once per posting, before adding grouped predictors. Restrict annual role summaries to 20 or more observations. The only qualifying occupation was Data Scientist.

| Year | Ads | Mean required | Median | Any required | Median words | Duration mention | Python mention | Python required |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 |303|0.320|0|83/303|639|271/303|112/303|2/303|
| 2025 |70|0.471|0|23/70|615|58/70|15/70|1/70|

Annual mention and required counts for all candidates are in the skills endpoint. For a composition check, cross source, occupation, title seniority, geography group and word count (up to 500, 501–1000, 1001–1500, above 1500). Retain strata with at least five ads per year. Require at least 50 and half of each year's sample in common support. Weight within-stratum mean differences by pooled retained counts. The 2025 minus 2024 difference was +0.115 tags across strata covering 245/303 and 54/70 ads respectively.

**Skill inflation remains unresolved.** Most seniority is unknown. Zero detected tags may mean missed requirements. No structured years of experience were available. Duration mentions can include unrelated periods. Sparse required labels, changing coverage and unverified extraction accuracy preclude assigning emerging or declining status or inferring a change in experience thresholds.

## C. Purchasing power

Use [BLS CPI-U](https://www.bls.gov/cpi/factsheets/cpi-series-ids.htm), national all items, unadjusted, series CUUR0000SA0. Convert each midpoint to January 2024 dollars by multiplying by 308.417 divided by its posting month's index. Compute both medians on identical matched rows across all retained roles. Require 20 matches per year. Two October 2025 ads lack a monthly index in the reference snapshot and were omitted from both medians without interpolation.

| Year | Matched / usable | Nominal median USD | January 2024 median USD |
|---|---:|---:|---:|
| 2024 |303/303|135,658|132,909|
| 2025 |69/71|138,667|131,976|

The nominal median rose while the real median fell in these samples. Changes in posting mix can explain either difference. Neither comparison measures wage growth for the same workers or the number of skills required.

## Reproduction

Run in PowerShell from the repository root. Use a dedicated migrated research database. For the original local database skip the three new-input commands and leave SKILLPULSE_CPI_SNAPSHOT unset to select 2026-12-29. For fresh retrieval carry the same vintage into both analysis commands. Upstream revisions, rolling BLS coverage and collection timestamps can change a new release.

```powershell
uv sync --locked --group analysis
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --locked --group analysis alembic upgrade head
# Only when sourcing new inputs
$env:SKILLPULSE_CPI_SNAPSHOT = Get-Date -Format yyyy-MM-dd
uv run --locked --group analysis python -m skillpulse.ingestion cpi --dataset official --origin real --snapshot $env:SKILLPULSE_CPI_SNAPSHOT
uv run --locked --group analysis python scripts/collect_study.py
# Recompute locally
uv run --locked --group analysis python scripts/run_study.py
uv run --locked --group analysis python scripts/run_eda.py --study
uv run --locked --group analysis pytest -q tests/test_statistics.py
```

The scripts generate candidates and executed notebooks in ignored `reports/phase5/`. Review provenance, suppression, diagnostics and disclosure counts before copying aggregate JSON to the statistics package, replacing the table and plot, and updating the reviewed digest in the API. Never publish private intake tables. The server does no fitting. GET `/api/v1/statistics` provides the manifest. Append `/salary`, `/disclosure`, `/skills` or `/cpi` for a reviewed section. Missing or altered releases fail closed. Review verifies scope and arithmetic, without validating the extractor against human annotations.
