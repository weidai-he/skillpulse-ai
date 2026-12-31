# Phase 3 evaluation

**Human-reviewed accuracy is pending.** Only the local rule system ran on
the evaluation texts. The transformer and LLM adapters passed integration
tests with fixtures. Neither has a measured performance result on this corpus.

## Federal postings

The [USAJOBS Historic JOA](https://developer.usajobs.gov/api-reference/get-api-historicjoa)
January 2024 series 1560 intake provided 25 accepted, unique Data Scientist
observations. All 25 matched announcement text by control number. This is a
single-source convenience sample. It cannot estimate U.S. skill prevalence
or compare occupations. The blind review file contains no proposed labels.

| Method | Completed | Failed | Median per text | Total extraction | API charges |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules v1.2, spaCy 3.8.21 | 25 | 0 | 32.78 ms | 872.30 ms | $0 |
| JobBERT | Unavailable | — | — | — | — |
| Structured LLM | Disabled | — | — | — | — |

The rules emitted 164 skill mentions, 38 experience spans, 21 education spans,
18 responsibilities, six seniority spans and no certification spans. These
are unverified extraction outputs. Zero detected mentions does not establish
absence. No gold precision, recall, F1 or error rates can be computed yet.

Federal text manifest SHA-256
`27ffd84920122c40036a395099faf20c597b4eaef0328582977dcfda1acf4c54`.

## Synthetic development regression

The [16 authored examples](../tests/fixtures/requirements.json) cover two cases
per target role across four seniority labels and eight U.S. jurisdictions.
Both CSV and Parquet paths ran through ingestion. These formats share a
synthetic authoring source. They do not demonstrate real provider diversity.
The expected labels were generated during development and used to refine
the rules. Scores below measure fixture agreement only.

| Rule revision | TP | FP | FN | Precision | Recall | F1 | Median | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1.0 | 49 | 3 | 1 | 94.23% | 98.00% | 96.08% | 0.89 ms | 21.00 ms |
| v1.1 | 50 | 2 | 0 | 96.15% | 100% | 98.04% | 1.40 ms | 27.89 ms |
| v1.2 | 50 | 0 | 0 | 100% | 100% | 100% | 1.65 ms | 45.05 ms |

Version 1.0 missed the preference cue in “Azure would be a plus.” The
incorrect priority produced one false positive and one false negative.
Two Machine Learning Engineer titles added two unsupported skill pairs.
Version 1.1 corrected the preference and version 1.2 excluded that title
construction. A separate unit test exposed a seniority false positive for
“sales qualified lead.” These changes require independent evaluation.

### Category results on the same synthetic documents

| Category | Expected pairs | v1.0 F1 | v1.2 precision | v1.2 recall | v1.2 F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Programming languages | 8 | 100% | 100% | 100% | 100% |
| SQL and databases | 6 | 100% | 100% | 100% | 100% |
| Statistics | 4 | 100% | 100% | 100% | 100% |
| Machine learning | 2 | 66.67% | 100% | 100% | 100% |
| Deep learning | 4 | 100% | 100% | 100% | 100% |
| Generative AI | 3 | 100% | 100% | 100% | 100% |
| LLM engineering | 2 | 100% | 100% | 100% | 100% |
| RAG | 2 | 100% | 100% | 100% | 100% |
| Cloud computing | 3 | 66.67% | 100% | 100% | 100% |
| MLOps | 2 | 100% | 100% | 100% | 100% |
| Data engineering | 4 | 100% | 100% | 100% | 100% |
| Data visualization | 5 | 100% | 100% | 100% | 100% |
| Software engineering | 2 | 100% | 100% | 100% | 100% |
| Distributed computing | 3 | 100% | 100% | 100% | 100% |

Each score counts unique canonical skill and priority pairs within documents.
The support is too small for generalization. Timing uses a local monotonic
clock around extraction and validation. It excludes initialization, data
retrieval and persistence. Single passes under varying system load do not
establish relative throughput. Local processing incurred no API charges.
Infrastructure and electricity costs were not measured.

Synthetic text manifest SHA-256
`bd2eaf0580d31414e5a83f17eeae0d88b661566efedd804ff05b2ebcfe9a3b6c`.

## Comparison limits

No approved pretrained skill checkpoint was available locally. A tiny
locally instantiated BERT classifier exercised the offline loader, overlapping
windows and original offsets using forced test logits. No fine-tuning took
place. Mock LLM tests covered strict response validation, cost arithmetic,
transient failure and retry logic. No paid request was made.

For a valid comparison, complete the [independent review](annotation.md),
expand the real data across providers, occupations and seniority levels and
run each approved method against exactly the same frozen records. See the
[operator guide](nlp.md) for reproducible commands. No method ranking is
supported by the current evidence.
