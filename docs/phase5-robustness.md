# Salary model checks

[Study design](phase5.md) · [Regression table with alternate outcomes](regression.csv)

## Estimability

Require 150 observations and ten per parameter, 20 observations and five employer labels on each side of a skill contrast, and ten observations per categorical level. Drop constant or sparse controls and incomplete numeric controls. Suppress rank-deficient fits, maximum non-intercept VIF above 10, leverage above 0.5, effectively constant residuals or invalid primary standard errors. These operational safeguards cannot guarantee power or eliminate bias.

The screened model used 371 rows and 18 parameters. AWS, Azure, Google Cloud, PyTorch, TensorFlow, Spark, Docker, Kubernetes, LLM engineering, RAG, statistical modeling and Excel lacked 20 per arm. No estimates were assigned to these skills.

## Dependence and diagnostics

Common pay schedules and templates may correlate errors within employer labels. Use finite-sample corrected clustered covariance with t inference when at least 30 labels are observed and none exceeds one quarter of rows. Otherwise use HC3. The primary model used 126 labels. Label inconsistencies and shared schedules across employers may leave residual dependence. The table includes HC3 and cluster standard errors on the log scale.

| Diagnostic | Screened model |
|---|---:|
| Adjusted R² | 0.1414 |
| Highest VIF (Python) | 4.77 |
| Maximum leverage | 0.147 |
| Cook's distance above 4/n | 24/371 |
| Studentized Breusch–Pagan p | 0.000499 |
| Jarque–Bera p | 5.44 × 10⁻¹⁰ |

Residuals show unequal variance and departures from normality. Diagnostic p-values are approximate under clustering. Robust covariance addresses uncertainty under its assumptions and cannot repair omitted variables or a misspecified conditional mean. Influential observations were retained.

## Sensitivity

All eight coefficients kept their direction when substituting either advertised bound for the midpoint. Magnitudes varied. For Tableau the lower-bound association was +10.02% and the upper-bound association +3.03% (60 mentions among 371). These are alternative outcomes, not confidence limits.

Restoring potential repeats solely for a diagnostic increased n to 404. Data visualization moved from −6.79% (adjusted p = 0.092) to −8.19% (adjusted p about 0.03). This sensitivity reinforces the decision to use screened ads. The unscreened fit is excluded from public endpoint estimates.

The conditional median sensitivity requires 300 rows, 20 per parameter and at least 40 observations on both sides of every skill contrast. Natural language processing had 39 mentions. Quantile estimates were withheld. The implementation also discards warned or nonfinite median fits.
