# Limits of the January 2024 case study

| Research question | What the sample supports | What remains unresolved |
| --- | --- | --- |
| Which skills appear most often? | Posting-level frequencies and priority tags in 22 announcements | National demand and verified mandatory skills |
| How do occupations differ? | One normalized occupation | Comparisons with the other seven target occupations |
| How do experience and seniority matter? | Duration mentions and a single title with a seniority signal | Comparable level or experience groups |
| How does pay vary geographically? | One D.C. median and a pooled distribution | Multiple eligible states, metro comparisons and cost-of-living adjustments |
| How does education vary? | Degree phrases with overlapping denominators | Verified minimum degrees and between-role variation |
| Which skills co-occur? | Pair counts, conditional frequencies, Jaccard and lift | Whether tools are substitutes, complements or hiring prerequisites |
| How do work arrangements differ? | A documented classification gap in 22/22 records | Remote, hybrid and on-site comparisons |
| Is the sample representative? | One month, one federal series, one provider and 10 jurisdictions | A national sampling frame, selection probabilities and provider comparisons |

## Selection and measurement risks

- The intake is a federal announcement sample. It misses private employers,
  many other public employers and openings outside the queried series. One
  posting may cover multiple vacancies. Collection occurred in December 2026 UTC
  for January 2024 opening dates. Do not interpret these as current vacancies.
- The two local intake databases overlap. Only the linked intake database is
  used. No counts were added across copies. Excluding ambiguous geography
  may particularly affect multi-location postings.
- The text screen marks similar records with different IDs as possible repeats.
  Federal hiring paths can legitimately share wording. The [findings](phase4-findings.md)
  include sensitivity to retaining all accepted IDs.
- The NLP extractor has no independent human accuracy estimate. Titles can combine
  multiple occupations. Degree alternatives and qualification templates raise
  mention counts. No mention is not evidence of no requirement.
- One posting lacks a usable range. Only closed employer ranges enter pay
  calculations. The source does not establish the base-versus-total distinction
  for these values. Midpoints are neither individual earnings nor offers.
- The five-observation threshold is a reporting convention for comparison
  tables, not a guarantee of precision or privacy. No probability sampling
  design or representative employer frame is available. We do not attach
  national confidence intervals, causal effects or statistical significance.
- Pair rules use small counts and multiple exploratory comparisons. High lift can
  be driven by two or three postings. Clustering stability conditions on fixed
  vectors. It does not test future months, new providers or unseen occupations.
  PCA omits dimensions and should be read alongside full-space scores.
- Metro codes require reviewed geography. Remote eligibility and actual work
  arrangement require separate evidence. No missing field was inferred from
  an employer address, telework eligibility or a city name.

The sample can support quality checks and hypothesis generation. More providers,
independent annotation, comparable windows and verified worksite and arrangement
fields are necessary before making broader market claims.
