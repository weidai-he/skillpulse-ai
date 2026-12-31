# Why adding 460 advertisements did not justify retraining

I expanded the descriptive sample from 376 federal ads to 836 U.S. ads.
The private snapshot added 105 employers across 16 industry groups.
I checked the original artifact fingerprints before deciding which analyses
could use the new observations. That decision depended on two fields.

| Field | Audit finding | Product decision |
|---|---|---|
| Compensation | 204/460 private ads had USD fields, 111 included annualizable ranges and only 21 had high-confidence annual base pay across four employers. | Report availability separately. Withhold pay comparisons and retraining. |
| Description | 0/460 private descriptions were authorized for this workflow. | Preserve the 376-ad federal index. Never count unavailable skill evidence as absence. |

I added versioned coverage to the research page and an automated check
against the saved federal results. The [evidence matrix](../research-evidence-matrix.md)
identifies what would change these decisions.

## An earlier warning from federal qualification templates

A candidate deciding whether to prioritize statistics might start with frequency. In the January pilot, statistics appeared in every retained Data Scientist announcement. Removing a shared degree-field phrase left six of 22 ads with the word. The product therefore separates mentions, required skills and preferred skills, and exposes sample coverage beside results.

## From question to design

I used USAJOBS historical series 1560 to obtain a reproducible federal sampling frame. The broader two-year study retained 376 distinct ads after geographic, title and overlap screening. I kept the pilot separate. Employer pay schedules, incomplete seniority and changing templates limit what adjustment can accomplish.

For salary analysis I compared advertised range midpoints within the dominant occupation. None of eight adjusted contrasts cleared the false discovery threshold. For prediction I purged related ads across time windows. The learned model reduced MAE by USD 1,082 against the global median on 27 cases. The remaining USD 24,179 MAE and uncertain compensation basis make this a research demonstration.

## Product decision

I separated numerical tools from retrieval. A question about prevalence needs a denominator. A question about a requirement needs evidence text. Fusion reached 0.839 NDCG@5 on automatic references, but tag agreement rewards the same terminology used to create the labels. The interface exposes sources and withholds unsupported answers.

## What I would validate next

Prioritize independent human labels for requirements and search relevance, comparable nonfederal sources with documented rights, and explicit base-pay labels. Require a native database restore drill and measured concurrency before opening public traffic.

[Research register](../evidence.md) · [Architecture](../architecture.md) · [Interview questions](interview-preparation.md)

