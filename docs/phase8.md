# Interactive analytics workspace

[Desktop overview](figures/web-overview.png) · [Mobile](figures/web-mobile.png) · [Dark mode](figures/web-dark.png) · [Skills](figures/web-skills.png) · [Predictor](figures/web-predictor.png)

The screenshots show the local Next.js application in Chrome with the research API running. The underlying cohort consists of screened historical federal advertisements. Current vacancies, total national employment and private-sector hiring cannot be inferred from it.

## Start research mode

Use Python 3.12, uv and Node.js 24. From the repository root, prepare the [federal cohort](phase5.md), [career index](phase7.md) and optional [reviewed salary artifact](salary-models.md). Raw observations, weights, credentials and local databases are excluded from Git. For a fresh clone without these private inputs use the [demo workflow](../README.md#start-the-demonstration-locally-without-docker).

With an existing research database, use PowerShell to configure separate research and demonstration connections. Set the approved proxy path and digest from the model card in this terminal if prediction is needed.

```powershell
uv sync --locked --group ai --group ml
$env:SKILLPULSE_DEMO_DATABASE_URL = "sqlite:///data/demo/dashboard.sqlite"
$env:SKILLPULSE_DATABASE_URL = $env:SKILLPULSE_DEMO_DATABASE_URL
uv run --no-sync alembic upgrade head
uv run --no-sync python -m skillpulse.db.seed
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --no-sync alembic upgrade head
uv run --no-sync python -m skillpulse.ai.index
uv run --no-sync uvicorn skillpulse.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal run

```powershell
Set-Location frontend
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open [research](http://127.0.0.1:3000/) or [synthetic mode](http://127.0.0.1:3000/?mode=demo). Set API_ORIGIN in the Next.js server process for another backend. The browser uses an allowlisted same-origin proxy. Private keys, artifact paths and database URLs stay on the server. No resume or chat content goes into URLs or persistent storage. Only color and navigation preferences use local storage.

## Pages and data contracts

| Route | Data and behavior |
|---|---|
| / | Monthly or quarterly counts, USD ranges, skill mentions, geography and role mix |
| /geography | Selectable state map, state table and conditional metro comparison |
| /skills | Mention priorities, joint counts, exploratory groups and role breakdown |
| /salaries | Advertised midpoint bands, geography, experience and seniority summaries plus the unfiltered association study |
| /inflation | Fixed annual skill evidence and explicit trend abstention |
| /roles | Multi-role selection with suppression for sparse cells |
| /predictor | Reviewed USD midpoint proxy and SHAP terms, with unsupported inputs rejected |
| /jobs | Search titles, employers, cities and skills, sort, paginate and open historical USAJOBS links |
| /resume | Temporary pasted text or raw PDF/DOCX uploads, linked matches, gap evidence and priorities |
| /copilot | Independent questions, supported suggestions, sample metadata and evidence links |
| /research | Collection notes, limitations, NLP, statistical, ML and retrieval evaluations |

FastAPI GET /api/v1/analytics/workspace computes a page from a single eligible cohort. Next.js uses TanStack Query with mode, section and filters in each cache key. TanStack Table handles sorting and pagination. The browser renders Recharts, local Inter fonts, Lucide icons and shadcn/ui buttons. State shapes use us-atlas Albers geometry derived from 2017 Census boundaries with topojson-client and d3-geo. Regional counts use the posting state. D.C. has an enlarged locator and the State dropdown provides an equivalent keyboard selection.

Occupation, state, metro, experience band, seniority, inclusive start and end, work arrangement and source travel between analytical pages in the URL. Changing mode resets filters. The current source lacks identified metro, structured experience and work-arrangement observations. The filter dialog marks unavailable dimensions. The dashboard uses observations between the earliest and latest selected ads. Interior zero-count months mean no observed ads. Blank salary sparkline segments denote fewer than five ranges. Shares use the selected population or the displayed analyzed subset. Job search text narrows the local table after workspace filtering. JSON export contains the page data and workspace filters, independent of table sorting or pagination.

The co-occurrence table covers the eight most mentioned skills. Exploratory clusters process skills by descending frequency and assign each to the first group where every pair shares at least five postings and Jaccard similarity at least 0.20. Unmatched singletons are omitted. These groups are descriptive.

GET /api/v1/analytics/evaluations reads existing evaluation reports. GET /api/v1/statistics/skills and /salary provide fixed reviewed studies. No filtered refits are claimed. The fixed-release pages label their scope. Adjusted estimates are hidden for filtered salary views. Synthetic mode disables the research reports and career tools. The historical archive has no verified base salary target or validated prediction interval. Skill inflation and emerging or declining classifications remain unresolved. Historical source links can expire.

Career forms POST only to the existing [career service](phase7.md). The skill-only matcher uses recommendation evidence from cited historical ads. The NLP and retrieval evaluations lack human-reviewed ground truth. The copilot supports the documented question patterns and abstains outside its scope.

## Verification

From the repository root use the full optional environment when testing all backend components.

```powershell
uv sync --locked --group ai --group ml --group transformer --group analysis
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src tests scripts
uv run --no-sync pytest -q
```

For the full browser suite, keep both local servers running with the indexed research cohort, separate synthetic database and reviewed proxy configured. From frontend run

```powershell
npm run unit
npm run typecheck
npx prettier --check app components lib tests playwright.config.ts
npm run build
$env:PW_CHANNEL = "chrome"
$env:SKILLPULSE_WEB_URL = "http://127.0.0.1:3000"
npm test
```

Without SKILLPULSE_WEB_URL, Playwright starts isolated demo servers and skips the research-only cases. The live suite checks API agreement, filtering, empty and retry states, chart grouping, downloads, all routes at 390 pixels, table sorting, matching, PDF upload, evidence citations and model explanations. Axe checks the light and dark overview against WCAG 2.0/2.1 A and AA rules. This automated coverage does not constitute a full accessibility audit.
