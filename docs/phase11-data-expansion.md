# Phase 11 · Private-sector data expansion

**Decision — descriptive research only.** The snapshot adds 460 screened ads to a separate research version. The first 1,000-private-ad milestone remains open. No retraining, deployment or scheduled task registration took place.

[Source decisions](source-feasibility.md) · [Employer registry](../infrastructure/employers.json) · [Pilot](pilot-v1-2026-12-30.json) · [Coverage](private-v1-2026-12-30.json) · [Salary quality](private-salary.json)

## Scope and provenance

The registry contains 250 directory entries for 244 distinct employer names. Candidates came from the free Stapply company directory joined to relevant U.S.-tagged board metadata. The careers URL is the employer's hosted board URL. Candidate-only fields are leads. Manual board checks used public board identities, official redirects or indexed employer postings on the hosted board. Examples include [Waymo](https://job-boards.greenhouse.io/waymo), [Anthropic](https://job-boards.greenhouse.io/anthropic), [Xometry](https://job-boards.greenhouse.io/xometry) and [Zoox](https://jobs.lever.co/zoox). Verification timestamps record the UTC registry review batch. Verification establishes board identity only. Industry is a manually assigned broad group, not NAICS. Private means nongovernment employers, including government contractors and publicly traded firms.

149 distinct employer mappings were enabled for factual metadata only, 127 Greenhouse and 22 Lever. The other 101 entries remain disabled. The verify command checks configuration and compares provider, company, slug and board URL against the directory. Recheck identity and terms manually before enabling changes. No employer list endpoint was guessed or brute-forced.

The live source was [Stapply](https://data.stapply.ai/) on 2026-12-30. Projected U.S. title candidates numbered 2,016 Greenhouse and 404 Lever before registry selection. A separate Ashby feasibility projection was discarded. Direct API connections contributed zero rows. No job descriptions were retained. Source labels and location strings are private review evidence. Retain dated factual projections and the registry locally for replay. Check upstream removal requests before disclosure. The files refresh in place. A new download cannot reproduce an old vintage by changing its filename.

## Dataset registry and decisions

| Version | Denominator and use |
|---|---|
| federal-1560-2024-25 | 376 federal ads. Published statistics and models retain this version. Federal cohort fingerprint begins 6798528b. |
| pilot-v1-2026-12-30 | 20 boards, 402 selected, 261 geographically verified, 177 verified role matches, 25 duplicate flags, 152 retained from 17 employers. Nested within the full selection. Never add it again. |
| private-v1-2026-12-30 | 1,177 selected, 722 geographically verified, 535 verified role matches, 460 retained. Greenhouse contributes 385 and Lever 75. |
| combined-v1-2026-12-30 | Read-only union of 376 federal and 460 private ads. Federal fingerprint must match. Total 836. Never use the two sectors as successive time periods. |
| synthetic-us-v1 | Separate demo database, outside every research version. |

The pilot review confirmed mixed employers, plausible state labels and explicit remote evidence. It exposed incomplete pay periods, template collisions and 141/402 geographic quarantines. Scaling was limited to verified metadata boards. The pilot did not authorize salary estimation.

Full exclusive decisions reconcile to 1,177. Retained 460, duplicate groups 70 exact metadata or requisition and five near, 198 title reviews, 97 excluded titles, 224 ambiguous locations, 115 multi-location decisions and eight invalid HTTP-only Block links. All eight were individually reconciled and excluded before approval. Counting geography independently of title gives 290 ambiguous and 157 multi-location cases, 447/1,177. Do not sum overlapping flags. Largest employer share is 21/460. Transportation is the largest of 16 industry groups at 68/460. California accounts for 181/460. Observed state coverage is 24 states and DC with 74 other ads lacking a specific state. All eight occupations occur. BI Analyst has just one observation.

## Method and limits

Existing adapters for federal history, files, references and restricted Adzuna remain separate. The private command reuses Alembic revision 0004, SQLAlchemy etl_batches, etl_observations, etl_references, standard page transactions, title classification, state rules and annualization. No database migration is needed. The pilot and full ledger each have separate checkpoint identities. Partial runs cannot be promoted. A reference row pins the reviewed decision digest. The combined view verifies the original federal fingerprint and the private release on read.

- Require U.S. country metadata and a parseable U.S. city and state or explicit U.S. remote evidence. Reject mixed-country evidence and quarantine conflicting locations. City checks are syntactic. Military facilities and regional labels can appear. No authoritative county identifiers were available, so MSA is withheld. Do not infer metros or state from headquarters.
- The title prefilter is deliberately narrower than all possible job names. Use single-role phrase matches with exclusions. Related analytics engineering requires explicit pipeline responsibilities when authorized text exists. Ambiguous roles stay outside the release. Review reports/RELEASE/review.json locally. Record the ID, original evidence, reviewer, reason and date before proposing rule changes. Rerun a new version and reconcile the differences. Never edit a reviewed row.
- Source-reported dates run from May 4, 2022 to December 29, 2026. No missing publication date is filled with the collection time. Daily cohorts count a posting once. History groups source, board and posting ID with first and last observed times, version hashes and observation decisions. Missing ads remain unconfirmed. Neither a network error nor absence establishes closure. Compare versions by identity, never sum daily totals.
- Deduplication blocks on employer and role. It uses source IDs, requisitions and normalized factual content, then similar titles within 14 days at the same location with similarity at least 0.91. Without description rights, identical metadata can collapse separate openings and renamed reposts can escape detection. The 75/1,177 flag rate measures the rule, not adjudicated accuracy.
- 204/460 ads had reported USD pay fields. These are board-derived disclosures as labeled by the pipeline. Employer origin has not been independently checked against every original ad. The 216 salary components include seven multi-tier ads and 103 components without a period. 111/460 ads have a two-sided annualizable range. Only 21/460 have explicit base evidence, annual period and complete USD bounds. The broader Explicit base UI option includes labels without a verified annual period. No tier averaging, missing-period inference, bonus or equity addition. The dashboard uses single compatible ranges only. Hourly pay uses 2,080 hours, weekly 52 and monthly 12. Pay availability differs markedly by source.
- Missing descriptions prevent private NLP, semantic ranking and credible skill comparisons. No annual base model, inflation claim or new salary regression follows. The existing predictor, released statistics and career index remain federal. Results describe observed listings only.

## Windows reproduction

Use PowerShell at the repository root with uv and Python 3.12. Retain the existing research database. A fresh database supports a private-only release. The combined view additionally requires the original [federal inputs](phase5.md).

```powershell
uv sync --locked
$env:SKILLPULSE_DATABASE_URL = 'sqlite:///data/processed/intake.sqlite'
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.ingestion.private verify
uv run --locked python -m skillpulse.ingestion.private pilot
uv run --locked python -m skillpulse.ingestion.private validate --pilot
```

Inspect the printed digest, exclusion queue and salary evidence. Supply the inspected digest below, never automatically approve the latest hash. For the original acquisition the recorded hashes are in the linked reports. A new vintage requires its own review.

```powershell
$pilotHash = Read-Host 'Reviewed pilot digest'
uv run --locked python -m skillpulse.ingestion.private snapshot --pilot --review $pilotHash
uv run --locked python -m skillpulse.ingestion.private full
uv run --locked python -m skillpulse.ingestion.private dedup
uv run --locked python -m skillpulse.ingestion.private validate
uv run --locked python -m skillpulse.ingestion.private coverage
$releaseHash = Read-Host 'Reviewed full digest'
uv run --locked python -m skillpulse.ingestion.private snapshot --review $releaseHash --excluded-invalid 8
```

The eight exclusions apply only to this release. Default zero. Never use a number without reviewing the rows. Deduplication occurs at load time. The dedup, validate and coverage commands regenerate the decision, quality, history and salary reports without modifying the intake. Use --day 2026-12-30 for the saved vintage and --directory data/raw/company11.parquet to verify against the locally retained directory. A new day reads the current public partitions and creates a separate version. Existing projections are reused. The registry and selection hashes prevent silent changes on replay. Run one collector at a time.

```powershell
.\scripts\collect-private.ps1 -Command incremental
.\scripts\collect-private.ps1 -Command coverage
uv run --locked uvicorn skillpulse.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Start Next.js per the [README](../README.md). Choose More filters, Dataset version, Apply filters, then reopen to choose from the new release. The shared analytics query accepts release, sector, industry, employer, source, provenance and collected (ISO date). For example, GET /api/v1/analytics/workspace?release=combined-v1-2026-12-30&sector=Private. Fresh clones do not include the local observations or model weights.

## Optional Windows scheduling

No task was registered. After explicit approval, open Task Scheduler and create one task running as the local account with uv on PATH. Choose Daily or Weekly with a single morning trigger after the feed update. Set the program to powershell.exe and arguments to `-NoProfile -NonInteractive -File "C:\path to repo\scripts\collect-private.ps1" -Command incremental`. Use the absolute repository root as Start in. Respect local execution policy. Choose Do not start a new instance, limit retries and check the exit code, reports and incomplete partitions. Schedule collection only. Review each release separately. Disable the trigger when terms or registry mappings change.

## Validation

Use uv run --locked pytest, Ruff and mypy. The expanded optional environment also exercises AI and ML fixtures. For the browser run set SKILLPULSE_WEB_URL to an indexed local workspace and PW_PRIVATE_RELEASE to private-v1-2026-12-30 before npm test. Results and limitations are recorded in the [roadmap](roadmap.md).

