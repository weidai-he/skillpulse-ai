# References and research transparency

## Data and access

- U.S. Office of Personnel Management. [USAJOBS historical announcements](https://developer.usajobs.gov/api-reference/get-api-historicjoa). Series 1560, 2024–25. SkillPulse links announcement text to the structured observations. See [federal intake](../phase5.md).
- Stapply. [Public job posting snapshots](https://data.stapply.ai/) and [terms of service](https://www.stapply.ai/terms). December 30, 2026 vintage, Greenhouse and Lever metadata partitions. The provider dedication excludes employer-authored text. No descriptions are distributed with this article.
- David. SkillPulse AI. [Collection and screening](../phase11-data-expansion.md), [dataset card](../evidence.md), [current evidence matrix](../research-evidence-matrix.md) and [descriptive tables](../research-distributions.md). The private pilot overlaps the full snapshot. Synthetic records are isolated.

## Methods and evaluations

- David. [Federal qualification-language pilot](../phase4-findings.md), [annotation protocol](../annotation.md) and [NLP evaluation](../nlp-evaluation.md). Rule output is provisional.
- David. [Adjusted associations](../phase5.md), [robustness checks](../phase5-robustness.md) and [selection limits](../phase5-limitations.md). The analysis is exploratory.
- Benjamini, Y., and Hochberg, Y. (1995). [Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x). Journal of the Royal Statistical Society, Series B, 57(1), 289–300.
- David. [Temporal prediction benchmark](../phase6.md) and [model cards](../salary-models.md). The prediction target is the midpoint of the advertised annual range.
- David. [Search and career assistant evaluation](../phase7-evaluation.md). The ranking comparison uses tag-derived judgments. The assistant checks include fictional résumés.

## Reproducing the publication

From the repository root use Python 3.12 and uv. Run `uv run --locked --group publication python scripts/generate_publication_figures.py` to rebuild the figures, standalone HTML, abstract and Medium copy from the article and reviewed artifacts. Add `--check` to compare a fresh rendering with saved outputs. The LinkedIn draft is edited separately. Open article.html in a browser. It needs no network connection or application server.

With the original local database available, run `uv run --locked python scripts/audit_research.py --check` to reconcile the reviewed aggregates against the stored observations. A fresh checkout supports figure reproduction from the aggregate files. It cannot reconstruct the dated snapshot from a later feed. The [evidence register](evidence-register.md) maps results to source files. External links require connectivity. Repository links in the Markdown edition assume the original directory structure.

## Authorship and review status

David is the named author. AI assistance supported drafting, coding and editorial review. This is a research article based on a local project. No independent peer review, human relevance study or public deployment is claimed. No new salary model was trained for this publication.

