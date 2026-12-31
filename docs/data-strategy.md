# Data strategy

The [Phase 2 intake guide](intake.md) records verified access, licensing conditions
and actual source coverage. The intended unit is a unique public
job advertisement. One advertisement may represent several hires. The observed
sample cannot establish the total number of U.S. vacancies.

## Source selection and provenance

Start with an employer feed or public-sector API that permits the intended use.
Consider licensed aggregators only after reviewing overlap, costs and access
rights. Obtain approval before provisioning paid services. Use government
occupation and geography tables as versioned reference data. Keep aggregate
benchmarks separate from individual ads.

Record access conditions, retention limits and redistribution permissions before
collection. Capture provider, query filters, page counts, failures, source ID,
URL, UTC collection time, source posting date when available and content hash.
Store permitted real inputs in `data/raw/`, normalized derivatives in
`data/processed/`, and synthetic examples in `data/demo/`. Label origin at
creation. Never publish raw text without permission or retain unnecessary
personal contact details.

## Geographic eligibility

- Accept physical jobs with an unambiguous worksite in one of the 50 states
  or Washington, D.C. Exclude territories and foreign worksites. Employer
  headquarters, USD pay and English text do not verify a worksite.
- Require explicit U.S. candidate eligibility for remote work. Preserve state
  restrictions. Count nationwide remote ads once nationally and leave state
  unspecified. A bare remote label is insufficient.
- For mixed locations retain only independently verified U.S. options.
  Quarantine ambiguous or conflicting eligibility. Record the source field
  or permitted text span and the reason for every decision.
- Normalize state abbreviations and FIPS codes. Assign a metropolitan statistical
  area only with sufficient geographic detail and a versioned crosswalk.
  Multiple eligible locations can contribute to multiple local views. National
  counts use distinct ads and cannot be obtained by summing those views.

## Occupation definitions

Classify by primary responsibilities with title as supporting evidence. Assign
one primary role for totals. Preserve candidate labels and review ambiguous
cases. Map to versioned Standard Occupational Classification codes only where
the duties support the mapping.

| Role | Primary responsibility |
| --- | --- |
| Data Scientist | Use statistical inference, experiments or prediction to guide decisions |
| Data Analyst | Query data, investigate trends and interpret operational results |
| Machine Learning Engineer | Deploy, scale, monitor and maintain predictive systems |
| AI Engineer | Integrate AI models, retrieval and evaluation into applications |
| Applied Scientist | Develop and experimentally validate methods for specific product or domain problems |
| Data Engineer | Build reliable pipelines, data stores and transformations |
| Research Scientist | Investigate new methods or scientific questions in data science or AI |
| Business Intelligence Analyst | Define business metrics and maintain recurring reports or dashboards |

## Quality and availability risks

Match stable source identifiers first. Compare employer, requisition, duties,
locations and dates across providers. Do not merge solely on a common title.
Audit near matches and reposts against reviewed pairs. Preserve source links,
rule versions and rejected candidates for reproducible decisions where permitted.

Report counts by source, time, role and geography before and after exclusions.
Track missing pay, unknown eligibility, duplicate rates, stale ads and truncated
pages. A failed fetch is missing coverage, never zero demand. Withhold affected
comparisons when provider churn, changing filters or missing history make
periods incomparable. If access lapses, pause publication and document the gap.
Synthetic fixtures may exercise the pipeline separately and cannot fill gaps.
