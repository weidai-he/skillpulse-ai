# Evidence register and dataset card

[Current conclusions](final-research-conclusion.md) · [Audit and release hashes](research-audit.json) · [Readiness](research-evidence-matrix.md)

## Phase 11 dataset card

The [dated private release and combined view](phase11-data-expansion.md)
are for descriptive counts only. Their [coverage](private-v1-2026-12-30.json)
and [salary audit](private-salary.json) are separate from the original
federal analysis below. Private means nongovernment employer. The source
is a single convenience snapshot with two ATS partitions, no descriptions
and no historical sampling denominator. No synthetic data or private rows
entered the reviewed federal models. See [source permissions](source-feasibility.md).

## Data engineering report

The unit is an advertisement. The [intake guide](intake.md) covers provider conditions, local CSV and Parquet inputs, and commands. Only the historical USAJOBS series supplies the main posting observations. O*NET is a classification reference, OEWS an occupational benchmark and CPI-U a price index. None contributes extra ads. No Adzuna coverage is assumed.

[Collection](../scripts/collect_study.py) requests eight separate quarters, attaches announcement text and runs the rules. Preserve source identifiers, parameters, collection times and origin on replay. Inspect completion and quarantine counts before fitting. Avoid adding the January pilot to its parent study.

| Disposition | Records |
|---|---:|
| Intake decisions | 878 |
| Geographic ambiguity | 293 |
| International | 13 |
| Outside role definitions | 153 |
| Invalid | 6 |
| Duplicate at intake | 4 |
| Accepted | 409 |
| Additional overlap exclusions | 33 |
| Retained | 376 |

The [manifest](../src/skillpulse/statistics/results.json) records the original batch provenance. Collection on December 29, 2026 covers ads posted January 2, 2024 through December 30, 2025. Of 376 retained ads, 373 are Data Scientist. The geographic filter admits the 50 states, DC and explicitly eligible U.S. remote positions. Thirty-three jurisdictions appear. Ambiguity exclusions and the federal sampling frame limit generalization. Structured experience, metro and work arrangement comparisons lack adequate coverage.

Keep advertisement text and private inputs outside Git. Review provider terms again before redistribution. The separate synthetic-us-v1 seed generates 3,626 simulated 2026 rows across eight roles and 51 jurisdictions. Seed 202612 fixes content while ingestion timestamps vary. Use it only to exercise software.

## Research reports and model cards

| Report | Result and boundary |
|---|---|
| [Exploratory analysis](phase4-findings.md) | Of 22 January pilot ads, six retain a statistics mention outside the common qualification phrase. |
| [NLP benchmark](nlp-evaluation.md) and [annotation protocol](annotation.md) | Rules v1.2 processed 25 federal texts with zero failures. Fixture results measure regression behavior. No human gold F1, live Transformer comparison or live LLM evaluation. |
| [Statistical study](phase5.md), [robustness](phase5-robustness.md) and [limitations](phase5-limitations.md) | 371 paid Data Scientist ads, eight skill contrasts, 126 employer labels. No discovery at 5% FDR. Skill inflation unresolved. CPI-U uses January 2024 dollars. |
| [ML evaluation](phase6.md) and [model cards](salary-models.md) | Fixed seed 1560, temporal evaluation and related-ad purging. The 27-ad test misses the 50-example interval gate. Base salary labels unavailable. |
| [AI evaluation](phase7-evaluation.md) | Ten tag-based retrieval queries and 15 authored career probes. PostgreSQL results used PGlite. No human ranking study or hosted generation trial. |

## Reproduction order

1. Run the [demo](../README.md#start-the-demonstration-locally-without-docker) or use a separate empty research database. Never copy synthetic rows into research.
2. For the January pilot use [analytics instructions](analytics.md). For the larger sample run the [PowerShell study block](phase5.md) from the repository root. Keep the database URL in the same shell for steps 3 and 4. Replays against revised public feeds may differ. Private raw snapshots are excluded.
3. Follow the [salary commands](salary-models.md) for proxy training, evaluation and local MLflow. Preserve splits and artifact checksums. Do not promote a proxy to the base-pay endpoint.
4. Follow [index setup](phase7.md) with approved local weights, then [retrieval and career evaluation](phase7-evaluation.md). Run [the workspace](phase8.md) with both optional groups for the combined research UI.
5. Compare candidate aggregates with the manifest, cohort fingerprint and regression CSV before publishing. Newly generated CPI sections also record the selected snapshot date. Review any new release separately. A matching calculation cannot establish representativeness.

