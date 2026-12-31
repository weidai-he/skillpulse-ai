# What the expanded SkillPulse sample can tell us

## Executive summary

The expansion added 460 private ads to 376 federal ads, a 122.3% increase relative to the 376-ad baseline. **The main gain is occupational breadth.** Machine learning engineers account for 134/460 private ads (29.1%), a role absent from the screened federal series. The increase in records yielded no new authorized description text and just 21 high-confidence annual base ranges from four employers. Keep salary models, adjusted associations and career evaluation on their original federal release.

[Complete distributions](research-distributions.md) · [Evidence and decisions](research-evidence-matrix.md) · [Reproduction](phase11.5-research-update.md)

## What changed

| Observed measure | Federal | Private |
|---|---:|---:|
| Share of combined-v1-2026-12-30 | 376/836 (45.0%) | 460/836 (55.0%) |
| Data Scientist | 373/376 (99.2%) | 117/460 (25.4%) |
| California | 10/376 (2.7%) | 181/460 (39.3%) |
| Washington, DC | 131/376 (34.8%) | 11/460 (2.4%) |
| No state recorded | 0/376 (0%) | 74/460 (16.1%) |
| Top five employer labels | 68/376 (18.1%) | 89/460 (19.3%) |
| Recorded USD pay bounds | 374/376 (99.5%) | 204/460 (44.3%) |

The 836 observations cover 36 recorded jurisdictions. USAJOBS series 1560 contributes 126 employer labels across 33 jurisdictions. Stapply contributes 105 employers across 24 states and DC. Agency labels can describe parent organizations. A count of 231 distinct labels does not establish 231 independent hiring entities.

Transportation (68/460, 14.8%) and technology (66/460, 14.3%) lead 16 analyst-assigned private groups. The two largest employer labels each contribute 21/460 (4.6%). Federal government is a sector label. There is no comparable federal industry coding for an industry-adjusted contrast.

## Why the pay comparison stops at coverage

The two federal exceptions were unpaid. Of 460 private ads, 256 (55.7%) lack reported USD pay fields. Missingness can reflect source extraction. Greenhouse supplied usable pay fields on 155/385 ads (40.3%) and Lever on 49/75 (65.3%). These figures measure field availability. They do not identify employer willingness to disclose pay.

The private release contains 216 pay components across 204 ads. Seven ads have multiple tiers. Of 460 ads, 111 (24.1%) include a two-sided annualizable range. Two of those have multiple tiers, leaving 109/460 (23.7%) single-range observations, comprising 99 yearly and 10 hourly ranges. Annualizing hourly rates assumes 2,080 hours. The 65/460 (14.1%) explicit base labels include 44 without a supported period. Only 21/460 (4.6%) satisfy the annual base screen. Source labels still require independent confirmation.

For the **federal midpoint study**, separate medians of the lower and upper advertised annual bounds were USD 117,962 and USD 153,354 over 374 ads. The basis is uncertain. These medians describe advertised endpoints, not a confidence interval or employee pay.

For **private label review**, the 21 explicit annual base observations have lower and upper endpoint medians of USD 200,000 and USD 230,000. Four employers supply all 21. Treat these figures as an audit of the selected labels only. No pay difference, ratio, pooled compensation estimate or subgroup ranking is supported. The audit requires 20 complete ads for even a within-definition endpoint summary. This descriptive floor does not establish adequate power or representativeness.

## Selection and missingness

The federal archive spans eight quarters in 2024–25. The private snapshot captured on December 30, 2026 includes older listings visible at collection. Its two feeds contribute 385/460 (83.7%) and 75/460 (16.3%) ads. Older posting dates do not reconstruct past flows. Title preselection, missing geography, employer approval, deduplication and continued visibility all affect inclusion. Of 1,177 private decisions, 447 (38.0%) had ambiguous or multiple locations across all title outcomes. Exact and near duplicates accounted for 75/1,177 (6.4%). The pilot overlaps the release.

Work arrangement is unknown on 692/836 (82.8%) and structured experience and metro are missing on 836/836 (100%). Missing private skill evidence affects 460/836 (55.0%). Treating these records as zero-skill jobs would bias prevalence downward. The descriptive counts cannot isolate sector effects, establish statistical significance or estimate national demand.

## What remains federal

All results below use **federal-1560-2024-25**, with task-specific subsets. No model was refit.

- [Salary inference](phase5.md) used 371 paid Data Scientist ads, log midpoints and employer-clustered errors. Zero of eight skill tests cleared the 5% Benjamini–Hochberg false discovery threshold. This does not establish zero association or a causal return.
- [Prediction](phase6.md) compared seven candidates using temporal splits and related-ad purging. Validation selected XGBoost. On 27 held-out ads its MAE was USD 24,179 versus USD 25,261 for the global median. Only 9/27 met serving rules. The small holdout and unknown pay basis preclude a base-pay release.
- [Retrieval](phase7-evaluation.md) achieved mean hybrid NDCG@5 of 0.839 across ten automatic tag-based queries in PGlite. The local extractive system passed 15/15 authored regression probes. Neither measure establishes human relevance or hosted LLM accuracy.

The next decision is whether authorized text, comparable periods and employer-diverse verified labels can support a new study. The [readiness assessment](research-evidence-matrix.md) records the evidence required before that decision.

