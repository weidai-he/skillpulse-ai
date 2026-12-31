# Predicting advertised pay

This report is frozen to federal-1560-2024-25. The later [private label audit](final-research-conclusion.md) did not change the training data or evaluation.

**Release decision — hold.** No eligible base salary labels were available. This comparison uses a separate research target, the midpoint of an advertised annual range of unknown compensation basis. It does not predict an employee's compensation.

[Model cards and operating instructions](salary-models.md) · [Full evaluation with subgroup and rolling errors](phase6-evaluation.json)

## Cohort and leakage audit

The [Phase 5 sample](phase5.md) contains 376 screened U.S. ads from USAJOBS series 1560. We excluded the two unpaid ads. The [historic API](https://developer.usajobs.gov/api-reference/get-api-historicjoa) supplies bounds and frequency without an explicit base-pay classification. All 374 annual ranges have unknown basis. The January pilot overlaps this sample and was excluded. No synthetic observations entered the analysis.

We applied the existing duplicate checks before partitioning. Within each time split, remove later ads sharing any earlier employer/city/state/occupation combination, employer/requisition pair, or long sanitized description after digit masking. Keep links from purged ads in the exclusion history. This conservative rule also removes some genuine repeat hiring. It does not guarantee independence between employers or prevent every rewritten duplicate. The benchmark measures transfer to less familiar postings.

| Partition | Time | Retained | Purpose |
|---|---|---:|---|
| Training | Jan–Jun 2024 | 138 | Fit and check two expanding-window folds |
| Validation | Jul–Sep 2024 | 39 | Select by MAE among the five learned regressors |
| Calibration | Oct–Dec 2024 | 45 | Estimate absolute residual quantile |
| Test | 2025 | 27 | Score frozen comparisons |

These partitions retain 249 ads and purge 125. The rolling folds train through February and April respectively and evaluate on the next two months after group purging. Fixed hyperparameters and seed 1560 precede evaluation. We refit each pipeline on the combined 177 training and validation records. No final test labels enter selection, fitting or interval calibration. Repeated execution on the same test split provides a reproducibility check only.

Only 9/27 test records met the API support rules. Offline scores include the 18 records the endpoint would reject. Accuracy for supported requests remains uncertain.

## Results for the unknown-basis proxy

All errors are USD, rounded to the nearest dollar. Each test metric uses 27 ads.

| Candidate | Validation MAE | Test MAE | RMSE | Median absolute error | R² |
|---|---:|---:|---:|---:|---:|
| Global median |25,458|25,261|31,146|21,820|−0.036|
| Occupation and state median |25,089|25,403|31,157|27,444|−0.036|
| Linear regression |28,105|27,643|35,412|21,458|−0.339|
| Ridge |24,684|24,483|30,404|18,542|0.013|
| Elastic Net |26,157|25,244|31,203|22,822|−0.039|
| Random forest |24,405|25,033|30,764|21,615|−0.010|
| **XGBoost** |**24,400**|**24,179**|**28,922**|**21,755**|**0.107**|

XGBoost led random forest by only about $5 in validation MAE. Its test MAE was $1,082 below the overall median and $1,224 below the occupation-state median. Ridge had a smaller median absolute error. Small samples and substantial errors make the ranking uncertain.

### XGBoost subgroup errors

| Dimension | Group | n | MAE | RMSE | Median absolute error | R² |
|---|---|---:|---:|---:|---:|---:|
| Occupation | Data Scientist |25|22,108|26,511|17,626|−0.054|
| Seniority | Unknown |24|24,528|29,291|22,091|0.118|
| Region | South |21|24,596|28,527|22,428|−0.144|

Groups overlap across dimensions. Suppress metrics for groups under five ads. Data Engineer (2), lead (1), mid level (2), Northeast (2) and West (4) fail this rule. No Midwest test rows were available. Poor seniority coverage prevents a meaningful level comparison. Negative subgroup R² indicates worse squared error than using that subgroup's observed test mean as a descriptive reference.

### Uncertainty

The nominal 90% split conformal interval uses the 42nd smallest absolute calibration residual among 45, centered on the prediction. The fixed width was $87,693. It covered 23/27 ads (85.2%). Require at least 30 calibration examples, 50 test examples and observed coverage of at least 85% for interval display. This operational screen does not prove conditional coverage. Time and employer shifts threaten exchangeability. No interval is served for this experiment.

## SHAP explanations

![Global SHAP results](figures/shap-global.png)

The degree mention flag had the highest mean absolute contribution ($5,426), followed by the pooled state indicator ($4,094). Degree wording can reflect templates or job grades. An infrequent category can represent previously unseen states. No attribution measures a causal effect of education, location or skill acquisition.

![Local contributions](figures/shap-local.png)

The first held-out example illustrates additivity, including negative contributions for absent skills. It is an offline example, irrespective of whether the serving rules admit the input.

![Dependence on degree mention](figures/shap-dependence.png)

The horizontal axis indicates absence or presence of a detected degree mention. Vertical dispersion reflects differences in model context across the 27 postings.
