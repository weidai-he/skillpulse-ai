# Selection and interpretation

[Study results](phase5.md) · [Regression diagnostics](phase5-robustness.md)

## Who reports pay?

Of 376 retained USAJOBS postings, 374 had usable ranges. Both exceptions explicitly specified “Without Compensation” in the source period. Neither is evidence of hidden paid compensation. No paid nondisclosure contrast was observed. These ads remain in requirement analysis and receive no imputed salary.

| Group | Usable / retained |
|---|---:|
| Data Scientist | 371/373 |
| Other eligible titles combined | 3/3 |
| DC | 131/131 |
| Maryland | 66/66 |
| Virginia | 46/46 |
| Other geography | 131/133 |
| Unknown seniority | 366/368 |
| Identified seniority combined | 8/8 |
| USAJOBS | 374/376 |

The two unpaid ads were in Massachusetts and Rhode Island. Counts describe coverage only. The disclosure endpoint omits individual groups under five. A single source, no paid nondisclosure group and no verified policy exposure or comparison design prevent estimating source differences or transparency effects. A disclosure propensity model, imputation or inverse probability weighting would lack empirical support here.

## External and internal validity

Complete-range analysis targets paid ads with usable ranges. Selection into this archive, series, geography screen and occupational title rules can still depend on job content and compensation. In particular, 293 ambiguous records were excluded before analysis. The observed rate of usable ranges cannot be generalized to private employers. The federal sample has no national sampling weights.

All work arrangements were unknown. Industry and standardized grade were unavailable. Seniority was unknown in 368/376 ads. Duration and degree indicators reflect phrasing rather than verified experience or education levels. Geographic pooling leaves local differences unmodeled. Clustering does not adjust away employer pay levels. Pay bands may span multiple grades and do not measure offers or realized earnings.

The second overlap check compares sufficiently long text using five-word shingles within seven days, matching employer, city, state, occupation, range and arrangement. A Jaccard score of at least 0.80 suppresses later matches. Templates can merge distinct vacancies and rewritten repeats may remain.

Comparing two uneven years within one series cannot establish a durable trend. Human verification of required versus preferred skills across periods, better seniority and grade measures, and replicated coverage across comparable sources are needed before making skill inflation claims.
