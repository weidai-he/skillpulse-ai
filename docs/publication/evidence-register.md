# Evidence register

Each entry covers the adjacent prose, abstract, figure captions and any repetition in the Medium or LinkedIn drafts. Counts use retained advertisements unless marked as decisions, components, employer labels, probes or queries. Percentages use the named denominator. Numerical identifiers and dates identify releases rather than acquisition targets.

## E1

**Composition, roles, employer concentration and geography · Figures 1, 3, 4 and 5.** [Reviewed aggregates](../research-audit.json), fields cohorts, and [full distribution tables](../research-distributions.md). The [audit query](../../scripts/audit_research.py) checks disjoint posting keys and release fingerprints. The 376 federal and 460 private keys yield 836 unique keys. The scope admits all 50 states and D.C. and explicitly U.S.-eligible remote roles. There are 36 observed jurisdictions. State and employer percentages retain missing-state observations.

Federal roles include 373 Data Scientist, two Data Engineer and one Data Analyst. Private counts in the chart follow the role field, including 134 Machine Learning Engineer, 117 Data Scientist, 77 Data Engineer and one Business Intelligence Analyst. Data Scientist shares are 373/376 = 99.2% and 490/836 = 58.6% combined. D.C. accounts for 131/376 = 34.8%, Maryland 66 and Virginia 46. California accounts for 181/460 = 39.3% of the private sample. Unknown private state, 74. Top five employer-label counts are 68/376 = 18.1% and 89/460 = 19.3%. All 16 private group counts, including 68 transportation, 66 technology and 56 healthcare, are in the industry field. No usable metro codes. Missing private text, 460/460.

For the known-state comparison, 460 − 74 = 386 private ads have a recorded state. California accounts for 181/386 = 46.9% of that subset.

## E2

**Pilot wording and extraction.** [January 2024 findings](../phase4-findings.md) and [rule evaluation](../nlp-evaluation.md). Before overlap screening, 25 federal texts were processed without execution errors. After screening, 22/22 retained ads included the common degree sequence, 6/22 still mentioned statistics after removing it and 5/22 carried the provisional required tag. The latter two measures answer different questions. No independently annotated accuracy estimate.

## E3

**Federal construction.** [Federal study](../phase5.md), [intake totals and batch dates](../../src/skillpulse/statistics/results.json). USAJOBS series 1560 across eight quarters in 2024–25. Of 878 intake decisions, 293 had ambiguous geography. Of 409 accepted, 33 were removed for overlap, leaving 376. Pilot records are not added again.

## E4

**Private selection · Figure 2.** [Acquisition log](../phase11-data-expansion.md), [board registry](../../infrastructure/employers.json), [full snapshot](../private-v1-2026-12-30.json) and [pilot](../pilot-v1-2026-12-30.json). The December 30, 2026 Stapply release used two partitions, Greenhouse and Lever. 149 enabled mappings, 105 retained employers. Sequential counts are fetched 1,177, verified 722, relevant 535 and unique 460. The 75 duplicate decisions comprise 70 exact or requisition matches and five near matches. The pilot is nested. This is a selected snapshot, not a historical census.

## E5

**Private pay quality · Figure 6.** [Salary audit](../private-salary.json), [private methods](../phase11-data-expansion.md), [endpoint counts](../research-audit.json) and [reconciliation](../final-research-conclusion.md). Of 460 ads, 204 report USD bounds, 111 have a compatible annualization and 109 have a single range. Among the 109, 99 use YEAR and 10 use HOUR. The [conversion rule](../../src/skillpulse/processing/normalize.py) uses 2,080 hours per year. Of 65 explicit base labels, 44 lack a supported period. The other 21 meet the annual evidence rule and span four employer labels. Classification rests on source metadata. There is no independent confirmation of every offer.

## E6

**Federal pay study.** [Model specification](../phase5.md), [pay selection](../phase5-limitations.md) and [diagnostics](../phase5-robustness.md). Of 376 federal ads, 374 have pay ranges. Both unpaid ads were in the 373-ad Data Scientist subset, leaving 371 observations. The fitted model uses 126 employer labels for clustered inference. The factor 100 converts the exponentiated log contrast less one into a percentage. This is an observational model of advertised midpoints.

## E7

**Multiplicity and uncertainty · Figure 7.** [All coefficients and interval endpoints](../regression.csv) and [reviewed fit and sensitivity fit](../../src/skillpulse/statistics/results.json). Eight estimable skills, zero adjusted p-values at or below 0.05. Machine learning appears in 138/371, association +5.78%, pointwise 95% interval +0.09% to +11.80%, raw p = 0.0466 and adjusted p = 0.1864. Data visualization has the smallest adjusted p = 0.0915. The [overlap sensitivity check](../phase5-robustness.md) gives approximately 0.03 before screening. Python is −6.86%, interval −16.51% to +3.90%. The plotted intervals use the primary clustered fit. They do not adjust for multiplicity.

## E8

**Prediction · Figure 8.** [Frozen experiment](../phase6-evaluation.json), [evaluation](../phase6.md) and [cards](../salary-models.md). Of 374 paid rows, 125 were purged. The remaining 249 split into 138 training, 39 validation, 45 calibration and 27 test rows. All seven errors come from test.*.mae. XGBoost USD 24,179 versus global median USD 25,261, a rounded difference of USD 1,082. Validation MAE for XGBoost and random forest differed by approximately USD 5. Ridge had the lower median absolute test error. The model supported 9/27 test inputs. The nominal 90% interval covered 23/27 and was USD 87,693 wide. Minimum test count for release was 50.

## E9

**Retrieval and assistant · Figure 9.** [Queries](../../tests/fixtures/retrieval.json), [PGlite rankings](../retrieval-postgres.json), [automated checks](../career-evaluation.json) and [evaluation protocol](../phase7-evaluation.md). On 376 federal ads, mean NDCG@5 across ten queries was 0.765 lexical, 0.703 vector and 0.839 hybrid. Figure generation checks means against per-query entries. The separate SQLite extractive assistant passed 15/15 authored probes. No human relevance or live generative score is reported.

## E10

**Rights and scope.** [Source decisions](../source-feasibility.md) and [Stapply terms](https://www.stapply.ai/terms). The release excludes private descriptions. Employer board verification does not establish research permission for employer-authored text.

## E11

**Reproduction and exclusions.** [Evidence audit](../phase11.5-research-update.md), [data card](../evidence.md), [audit script](../../scripts/audit_research.py) and [publication generator](../../scripts/generate_publication_figures.py). The [combined release](../research-audit.json) uses federal-1560-2024-25 and private-v1-2026-12-30, with fingerprints under cohorts. The union is combined-v1-2026-12-30. No synthetic row enters the paper. The code signs no claim of national coverage, human validation or operational deployment.

