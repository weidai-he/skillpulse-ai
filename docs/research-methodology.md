# Research methodology

See the [Phase 5 methods and findings](phase5.md) and [selection analysis](phase5-limitations.md)
for executed research. The original planning framework follows.

## Population and measures

Freeze the source manifest, observation window, eligibility rules, taxonomy,
deduplication version and code revision before analysis. Restrict official
results to verified, unique, real U.S. postings. Count each ad once in its
first observed cohort. Label collection dates separately from posting dates.
Exclude the initial backlog from estimates of newly observed demand.

- **Skill prevalence** measures the share of eligible ads with usable text
  mentioning a skill at least once. Report numerator, denominator and missing
  text share by role, location, work mode and source.
- **Compensation** summarizes disclosed base pay in USD. Preserve interval
  endpoints and period. Use midpoints only for closed ranges and label them.
  Annualize hourly pay only with documented hours and weeks. Separate bonuses
  and equity. Exclude ambiguous currency and report missingness by subgroup.
- **Associations** estimate differences in log annual base pay by advertised
  skill, adjusting for role, seniority, geography, work mode, source and time.
  Compare disclosed and undisclosed cohorts for selection bias. A coefficient
  cannot establish the pay effect of learning a skill.

Report sample sizes and interval assumptions. Where enough employers are
observed, bootstrap employer clusters to reflect dependence among ads. Intervals
do not correct source selection bias. Specify minimum cell sizes and comparison
families before publication, suppress sparse estimates and adjust for multiple
testing. Repeat analyses under alternative duplicate and pay assumptions.

Study changes in skill requirements only with comparable longitudinal coverage,
stable extraction definitions and comparable role mix. Compare a fixed source
panel with the full sample. Withhold historical inflation claims if comparability
cannot be demonstrated.

## Machine learning and NLP

Evaluate occupation classification and skill extraction against independently
reviewed labels. Compare rules with learned models using macro F1, per-role
recall and span precision and recall. For pay prediction, compare against a
training-only role median using median absolute error in USD and report subgroup
errors. Exclude pay text and target-derived fields from predictors.

Split by time, keep duplicate clusters together, fit preprocessing on training
data and reserve a final untouched test window. Check generalization to unseen
employers. Record splits, seeds, data versions and failures in MLflow. Withhold
deployment if data are insufficient or baseline improvements do not hold across
the intended groups.

## AI engineering

Plan retrieval over approved snapshot summaries and permitted evidence.
Compute numerical answers through validated aggregate queries. Require source
and snapshot references and abstain when coverage is inadequate. Evaluate on a
reviewed question set with answerable and unsupported requests. Measure retrieval
recall, citation support, numerical agreement, correct abstention, latency and
cost. Treat posting text as untrusted input. Test misleading instructions in
source text and prevent private data from reaching external models.
