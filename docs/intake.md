# U.S. posting intake and reference data

Phase 2 loads private audit tables. The API and dashboard continue to read only
the Phase 1 demonstration. Run commands at the repository root in a dedicated
PowerShell session. Keep the website and the different origins in separate
databases. Use a dedicated PostgreSQL database via a `postgresql+psycopg` URL
instead of SQLite if available. Run migrations once per database.

## Local, reproducible smoke test

```powershell
uv sync --locked
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/demo/checks.sqlite"
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.ingestion validate --path tests/fixtures/synthetic.csv --dataset checks --origin synthetic
uv run --locked python -m skillpulse.ingestion file --path tests/fixtures/synthetic.csv --source fixture --dataset checks --origin synthetic --allow-local-storage
uv run --locked python -m skillpulse.ingestion report --dataset checks --origin synthetic
uv run --locked pytest -q
```

Validation reads the whole input without writing records. It checks schema,
geography and title rules before deduplication. Empty files and schema errors
return a nonzero status. Review quarantine counts even when validation succeeds.
The included fixture has two eligible rows, one ambiguous and one international.

## Public sources

```powershell
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.ingestion usajobs --dataset federal-jan24 --origin real --series 1560 --start 2024-01-01 --end 2024-01-31
uv run --locked python -m skillpulse.ingestion report --dataset federal-jan24 --origin real
uv run --locked python -m skillpulse.ingestion onet --dataset official --origin real
uv run --locked python -m skillpulse.ingestion cpi --dataset official --origin real --snapshot 2026-12-29
uv run --locked python -m skillpulse.ingestion report --dataset official --origin real
```

The CPI API returns a rolling series. Use a new collection date for a new
snapshot. A snapshot name identifies the local retrieval and does not select
historical API vintages. Use distinct date windows for incremental federal
ingestion. Reusing a dataset across windows allows overlap detection.
To ingest an authorized national OEWS workbook or an archived O*NET release,
substitute actual filenames and release identifiers below.

```powershell
uv run --locked python -m skillpulse.ingestion oews --path data/raw/oesm24nat.zip --origin real --dataset official --snapshot 2024-05
uv run --locked python -m skillpulse.ingestion onet --path data/raw/occupations.xlsx --origin real --dataset official --snapshot archived-release
```

OEWS expects the national cross-industry table with AREA, AREA_TITLE, O_GROUP,
OCC_CODE, OCC_TITLE and A_MEDIAN. Supply one XLSX, a ZIP containing one XLSX or
a CSV/TSV export. Detailed occupations only. Suppressed cells stay null with
the original marker. O*NET uses the Occupation Data table with O*NET-SOC Code
and Title. Reference records never enter posting counts or salary observations.

## Restricted and local inputs

Use one origin per file. Confirm collection, storage, analysis and disposal
rights before importing. The local-storage flag records operator intent at
invocation and does not grant a license. Store an access and expiry record
outside the repository. The tool does not automatically purge expired content.
Keep time-limited feeds in dedicated databases and retire copies and backups
in accordance with the agreement. Do not import credentials or personal data.

```powershell
uv run --locked python -m skillpulse.ingestion validate --path data/raw/postings.parquet --origin real --dataset private
uv run --locked python -m skillpulse.ingestion file --source my-feed --path data/raw/postings.parquet --origin real --dataset private --allow-local-storage
```

Use the same commands for CSV. Supply UTF-8 headers. Input fields are structured.

| Fields | Interpretation |
| --- | --- |
| external_id, title, company, posted_on | Required stable source ID, original title, employer and ISO date. Use strings for IDs with leading zeros. |
| country, state, city, county_fips | Country and worksite evidence. Preserve five-digit county codes as text. |
| mode, remote_us | onsite, hybrid, remote or unknown. Set remote_us true only with explicit evidence of eligibility for U.S.-based applicants. |
| salary_min, salary_max, currency, period | Positive decimal amounts with at most two decimal places. Either bound may be missing. |
| basis, salary_source | base, total or unknown and employer, estimate or unknown |
| experience_years, requisition, url | Optional structured experience, requisition and permitted source link |
| is_synthetic | Optional row-level boolean. A conflict with the declared origin fails the page. Unmarked rows rely on the input declaration. |

Use `--msa-file path.csv` for a reviewed, vintage-specific county lookup with
columns `county_fips,msa,name`. Use five digits for each code and one row per
county. Filter the [Census delineation files](https://www.census.gov/programs-surveys/metro-micro/about/delineation-files.html)
to metropolitan areas before export. The batch stores a digest of the normalized
mapping. Keep the vintage and file with the source manifest. No metro is guessed
from city name alone. No live crosswalk was supplied.

For Adzuna, set ADZUNA_APP_ID and ADZUNA_APP_KEY in a private environment.
Only set ADZUNA_RETENTION_APPROVED=yes after confirming permission for the
actual retained fields. Use a dedicated migrated database. Keep reports private.

```powershell
uv run --locked python -m skillpulse.ingestion adzuna --dataset private-ads --origin real --query "data scientist" --snapshot search-001 --max-pages 1
```

## Source review

| Provider | Access, retention and reuse |
| --- | --- |
| [USAJOBS Historic JOA](https://developer.usajobs.gov/api-reference/get-api-historicjoa) | No authentication for this endpoint. [OPM terms](https://developer.usajobs.gov/guides/terms-of-service) allow storage, analysis and redistribution of open public fields, subject to specific exceptions. Cite USAJOBS and retrieval date. Respect changed listings and third-party rights. This project is independent of OPM. |
| [Adzuna U.S. search](https://developer.adzuna.com/docs/search) | ID and key required. [Terms](https://developer.adzuna.com/docs/terms_of_service) distinguish personal research, attributed listings and commercial licensing. Publishing derived figures requires a commercial license. Plan quotas and retention permissions require account-specific review. Refresh live ads and remove closed ones. On termination remove displayed material unless an agreement permits retention. No universal private archive period was established. |
| [O*NET database](https://www.onetcenter.org/database.html) | Public downloads without API credentials. Includes information from the O*NET 31.1 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). SkillPulse selects titles and codes and derives SOC prefixes. Preserve attribution and changes on redistribution. Respect listed exceptions and trademark rules. No fixed expiration identified for licensed data. |
| [BLS OEWS](https://www.bls.gov/oes/tables.htm) and [CPI](https://www.bls.gov/cpi/factsheets/cpi-series-ids.htm) | Public tables and [unregistered v1 API](https://www.bls.gov/developers/api_signature.htm). The [FAQ](https://www.bls.gov/developers/api_faqs.htm) gives a 25-query daily unregistered budget. BLS [public-domain guidance](https://www.bls.gov/opub/copyright-information.htm) permits retaining and redistributing these data. Credit BLS and exclude protected artwork and emblems. CPI-U CUUR0000SA0 is the unadjusted U.S. city average all-items index. |
| Private files and public archives | Rights depend on the actual release and upstream content. No default redistribution or unlimited retention is assumed. A public download link alone is insufficient. |

## Rules and recovery

1. Each batch is keyed by source, dataset, synthetic flag and snapshot.
   A file defaults to its SHA-256 digest. A completed key is a no-op.
   Changed inputs or parameters need a new snapshot. Use a new dataset for a
   reclassification study. Source IDs are first-seen within a dataset.
2. Each transaction commits a page and its next cursor together. Rerun the
   same command after a failure or page budget stop. Default budget is ten
   pages per invocation. Exit 2 can indicate partial coverage or CLI misuse.
   A report stays incomplete while any batch failed or remains partial.
   The client spaces requests by two seconds, ten for Adzuna, with three
   attempts for transient failures. It honors numeric Retry-After up to 120
   seconds and stops on longer or date-based delays. Coordinate plan limits
   across processes separately. Expired cursors require a new snapshot.
3. Unknown countries, mixed locations, contradictory evidence and unverified
   remote eligibility stay out of accepted records. Telework eligibility does
   not establish remote eligibility. The federal feed uses the sole worksite
   when present. Multiple worksites are held for review. International and
   territorial records are audit exclusions. Invalid rows retain issue codes
   and hashes. Other records retain selected fields and original titles.
4. Case-insensitive whole phrases and aliases in `processing/normalize.py`
   identify the eight roles. Multiple matches and unrecognized titles stay
   out. The [Data Scientists](https://www.onetonline.org/link/summary/15-2051.00)
   and [BI Analysts](https://www.onetonline.org/link/details/15-2051.01)
   mappings are provisional. Other roles remain unmapped pending duty review.
5. Annual USD multipliers are 1 yearly, 12 monthly, 26 biweekly, 52 weekly and
   2,080 hourly (40 hours × 52 weeks). These are full-time equivalents. Missing
   bounds stay null. Other currencies or unknown periods receive no annual USD
   amount. Federal zero placeholders become missing. Adzuna prediction flags
   distinguish estimates from advertised amounts. Missing periods stay unknown.
   Confidence is a rule label for conversion evidence, not a probability.
   Employer annual amounts are high, converted employer amounts medium, other
   supported amounts low and unsupported conversions unavailable.
6. Duplicate checks first use provider ID. Cross-ID candidates must match
   employer, city, state, work mode, role, requisition and pay fields, with a
   requisition or pay evidence present. Identical normalized titles on the same
   date are exact matches. A title similarity ratio of at least 0.90 within
   seven days marks a near match. Review links before research use. Similar
   openings can collide and changed ads can escape detection.
7. Source and status counts cover all received posting observations. Verified
   counts precede role and duplicate filtering. Date ranges, occupations and
   missing rates use accepted rows. No eligible rows yields null rates.
   Collection timestamps use UTC. Inspect `etl_observations.status` for
   quarantine and `duplicate_of` for matches. Do not publish partial batches.

## Verification and limits

A live January 2024 USAJOBS series 1560 retrieval on 2026-12-29 UTC returned
54 announcements. Of 32 geographically verified rows, 25 passed, six had
other titles and one was a near match. Another 21 had ambiguous geography and
one failed employer validation. All accepted titles mapped to Data Scientist.
One accepted posting lacked pay and all lacked structured experience. This
reflects field availability in a narrow federal sample. It cannot support
national estimates or historical skill trends.

The live O*NET download yielded 1,016 mappings. CPI returned 35 monthly entries
including a missing value preserved with its source footnote. Adzuna lacked
credentials. The BLS national workbook request returned HTTP 403. OEWS ZIP/XLSX
and local CSV/Parquet paths were exercised with synthetic inputs only.
No paid services, restricted scraping, NLP or model training were used.

Polars streams 500-row pages and reads Excel through fastexcel. A local extraction
check on 10,000 synthetic rows (the four fixture rows repeated 2,500 times)
produced 20 pages in 0.144 seconds for CSV and 0.106 seconds for Parquet.
These single runs measure file extraction only. They exclude database writes
and are unsuitable for capacity planning.
