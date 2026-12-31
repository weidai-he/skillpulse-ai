# Requirement annotation guide

## Population and independence

Use only geographically verified, accepted, deduplicated records from complete
batches with permitted text. Keep synthetic development examples separate.
The current live cohort contains one occupation and one provider. For a
broader study, sample independently within source, occupation and seniority
strata, including unknown seniority. Assign a stable random order within
strata, record eligible and sampled counts, and retain the selected IDs and
digests. Keep related postings and reposts on the same side of any split.
Freeze the test set before tuning. Do not fill missing strata with synthetic ads.

Use the [NLP commands](nlp.md) to export JSONL without model predictions. Give
each reviewer a separate copy and keep names out of the files. Two people
independently read the complete text and record all supported spans. An
adjudicator compares the reviews and resolves disagreements against this
guide. Save the consensus as a new file. Preserve id, source, role, digest
and body. Enter distinct reviewer pseudonyms in `reviewers` and set
`adjudicated` to true only after actual review. Preserve independent copies
and a decision log outside Git. The validator checks structure and evidence
but cannot verify reviewer identity or independence.

## Span rules

Use zero-based Python Unicode character offsets. The end is exclusive.
Count line breaks and any source markup exactly as stored. The first line is
the original title, followed by a newline and the provided description.
Select the shortest exact span that expresses the concept. Label each
occurrence, even if the same skill appears twice. Overlaps across kinds are
allowed. Leave confidence null for human labels.

- **Skill** uses the canonical value from the [taxonomy](../src/skillpulse/nlp/taxonomy.py).
  Keep the exact observed alias as the quote. Use the longest specific name,
  such as SQL Server. Do not derive SQL from PostgreSQL or infer skills from
  the occupation label alone. Record out-of-vocabulary candidates separately.
- **Priority** is required for minimum qualifications, explicit prerequisites
  and must-have items. Use preferred for bonus, desirable and optional items.
  Use unspecified for responsibilities, technology descriptions or uncertain
  modality. Local evidence takes precedence over headings. Exclude explicit
  negations, boilerplate and unsupported implications.
- **Short names** need programming context. Exclude R&D, vitamin C, ordinary
  uses of go and sales-qualified leads. Retain R, C and Go in language lists.
  SQL in a query or database context is a technical skill.
- **Experience** captures the stated duration or range including units and
  modifiers. Do not convert degrees into years.
- **Education**, **seniority** and **certification** capture the explicit
  degree, job level or credential. Avoid unrelated references to senior
  stakeholders and sales leads.
- **Responsibility** captures the complete technical action and object.
  Do not label benefits, application steps or generic employer descriptions.

For non-skill kinds, use the exact quote as value. For a body beginning
with `Required: Postgres`, one synthetic label would be

```json
{"kind":"skill","value":"PostgreSQL","priority":"required","start":10,"end":18,"quote":"Postgres"}
```

## Vocabulary provenance

The [O*NET OnLine Data Scientists software terminology](https://www.onetonline.org/link/demand/15-2051.00)
informed names including SQL, Amazon Web Services, Python, R, Tableau,
Scikit-learn, PyTorch and Git. No employer percentages or underlying
postings are copied. The 14 categories, alias lists, context rules and
modern engineering additions are project decisions. Examples include
sklearn → Scikit-learn, Postgres → PostgreSQL, LLMs → Large Language Models,
RAG → Retrieval-augmented generation and K8s → Kubernetes. Review ambiguous
groupings such as PySpark under Spark before changing taxonomy versions.
O*NET does not endorse this implementation.
