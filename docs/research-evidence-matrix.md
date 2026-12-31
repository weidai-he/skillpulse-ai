# Research evidence and readiness

## Claim register

| Claim family | Classification | Evidence and interpretation |
|---|---|---|
| January wording sensitivity | Verified using the original federal dataset | [Pilot](phase4-findings.md) retained 22 of 25 accepted January announcements. Statistics appeared outside the shared phrase in 6/22. The 25-text NLP timing run used the earlier denominator. Neither pilot adds rows to the expanded union. |
| 878 decisions, 409 accepted, 376 retained | Verified using the original federal dataset | [Study](phase5.md) and [dataset card](evidence.md). The 33 overlap removals precede analysis. |
| 371 regression ads, eight tests, zero discoveries at 5% FDR | Verified using the original federal dataset | [Regression table](regression.csv), [diagnostics](phase5-robustness.md). The 404-row sensitivity fit restores possible duplicates and is excluded. No causal claim. |
| CPI-adjusted pay | Verified using the original federal dataset | [CPI section](phase5.md) uses matched monthly observations in January 2024 dollars. No inference about skill inflation. |
| Seven models and 27 test ads | Verified using the original federal dataset | [ML artifact](phase6-evaluation.json). The proxy midpoint is distinct from base pay. MAE USD 24,179 vs USD 25,261. [Model cards](salary-models.md) withhold intervals and base serving. |
| 460 retained ads, 105 employers, 16 industry groups | Verified using the new private-sector dataset | [Release](private-v1-2026-12-30.json). 250 registry entries, 244 distinct names and 149 enabled mappings describe sourcing. Only 105 employers contributed retained ads. |
| 204 USD reports, 111 annualizable ranges, 109 dashboard midpoints, 21 high-confidence annual base ads | Verified using the new private-sector dataset | [Salary report](private-salary.json) and [audit](research-audit.json). Tiers, pay periods and provenance change the denominator. |
| Actual employer authorization, complete location correctness, independent validation of all salary labels and duplicate decisions | Pending independent validation | Public board identity is distinct from a text license. Review primary evidence and a stratified sample of accepted and rejected ads. |
| 836 screened advertisements, 122.3% increase over 376 | Verified using the combined dataset | [Recomputed tables](research-distributions.md). The underlying key sets are disjoint. This is sample growth, not a time trend. |
| 3,626 postings and all 51 jurisdictions in demo | Synthetic demonstration only | [Seed](../src/skillpulse/db/seed.py). The research union has 36 observed jurisdictions. |
| Rules, Transformer and structured LLM checks | Automated evaluation only | [NLP benchmark](nlp-evaluation.md). Rule timings on real texts, software tests on fixtures. No human accuracy claim. |
| Hybrid NDCG@5 of 0.839 and 15/15 probes | Automated evaluation only | [Ten ranked queries](retrieval-postgres.json) and [SQLite probes](career-evaluation.json) use the federal fingerprint. Proxy relevance and iterated cases. |
| 86 Python and eight browser tests in Phase 11 | Automated evaluation only | [Milestone history](roadmap.md). Phase 9 counts of 75 and seven are historical. Current checks are recorded in the [audit log](phase11.5-research-update.md). |
| USD 0 external charges | Automated evaluation only | The career artifact records zero tokens and zero external API charges for that run. This review used local computation and free documentation. |
| Audited lifetime project cost of USD 0 | Insufficient evidence | No comprehensive billing ledger. Free acquisition does not measure equipment, power or staff time. |
| Nationwide demand, sector pay premium, causal skill premiums or historical private skill inflation | Insufficient evidence | Frames differ in sector, source, period, text availability and geography. No population weights or common target. |

## Research readiness

| Objective | Decision | Evidence needed for broader use |
|---|---|---|
| Private descriptive analysis | Supported for recorded fields | Show denominator, missingness and acquisition date. Audit industry coding and duplicates before extrapolation. |
| Federal versus private | Composition and field availability only | Comparable sampling windows, common occupations, work locations, employer definitions and compensation basis. No sector test. |
| Adjusted associations | Preserve federal study only | Licensed text, validated labels, overlapping controls and sufficient exposed and unexposed employers. Recheck selection, dependence, diagnostics and multiplicity. |
| Salary retraining | Hold | Independently verify both USD base bounds and period. Expand beyond 21 observations at four employers, with independent train, validation, calibration and future test groups. Retain the [model gates](salary-models.md). |
| NLP extraction | Private blocked | Permission to retain and process descriptions. Double annotate across sources and roles, adjudicate disagreements and benchmark spans on unseen ads. |
| Skill co-occurrence | Private blocked | Stable taxonomy, comparable extraction, reliable joint support and sensitivity to templates and duplicates. |
| Resume matching | Federal prototype only | Authorized requirement evidence, consented or fictional profiles and independently judged ranking and gap relevance. |
| Historical skill inflation | Insufficient evidence | Repeated comparable cohorts, exclusion of initial backlog, consistent extraction and controls for composition, source, length and seniority. |
| Retrieval and RAG | Preserve federal automated results | Authorized indexed text, pooled blind relevance judgments, reviewed numerical answers and citation checks on held-out questions, plus injection and abstention tests. No external calls required. |

