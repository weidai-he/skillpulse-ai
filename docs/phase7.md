# Career intelligence for historical U.S. postings

SkillPulse indexes the [Phase 5 federal sample](phase5.md). The verified local snapshot contained 376 deduplicated USAJOBS series 1560 ads posted between January 2, 2024 and December 30, 2025. See the [collection timestamps](../src/skillpulse/statistics/results.json) and [source terms](intake.md). This project is independent of OPM. Historical ads may be closed or unavailable. Coverage is concentrated in Data Scientist roles. No inference about all U.S. openings, individual hiring prospects or causal salary effects is supported.

[Evaluation results](phase7-evaluation.md) · [Implementation](../src/skillpulse/ai) · [API](../src/skillpulse/api/career.py)

## Local workflow

From PowerShell at the repository root, use the existing private research database or reproduce the [federal study collection and extraction](phase5.md) first. No dashboard demo data is indexed.

```powershell
uv sync --locked --group ai
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --locked --group ai alembic upgrade head
uv run --locked --group ai python scripts/fetch_encoder.py
uv run --locked --group ai python -m skillpulse.ai.index
uv run --locked --group ai uvicorn skillpulse.api.main:app --host 127.0.0.1 --no-access-log
```

The encoder fetcher checks the existing model first. The Docker API image installs AI dependencies but needs a read-only mount of the verified local folder at /app/models/minilm. No model weights or research databases are bundled.

For PostgreSQL, use an owner connection for migrations and indexing. The server must supply pgvector. Set SKILLPULSE_DATABASE_URL to the PostgreSQL URL in the environment before the commands above. With a separate source database, import build from skillpulse.ai.index and call build(source_engine, target_engine) with the migrated engines. Keep source and destination credentials out of shell history. Run [the role script](../infrastructure/career-reader.sql) once as administrator and configure login authentication separately. Set SKILLPULSE_CAREER_READER_URL in the API process to a dedicated postgresql+psycopg reader connection. The owner must not serve career requests. Other application routes retain their existing connection.

### Index and retrieval

1. Read the verified, nonsynthetic cohort and require complete extraction. Build searchable job text from occupation and cleaned description. Embed taxonomy terms with their category and aliases. Store the source snapshot, text digest, model version, metadata, versioned 384-dimensional vectors and separate requirement priorities. A replacement publication removes stale entries. The initial build encoded 477 documents including 101 skills. An unchanged run encoded zero. Vectors are reused, while metadata, tags and SQLite full-text entries are refreshed atomically. Use one publisher at a time.
2. Run the pinned Sentence Transformers all-MiniLM-L6-v2 ONNX export locally. Truncate each chunk to 256 tokens and retain overflow chunks. Pool non-padding hidden states across chunks, then normalize once per document. Group 24 documents at a time with at most eight chunks per inference call. Quantized model results can vary slightly across hardware.
3. Apply all metadata predicates before ranking. PostgreSQL uses an English GIN text index and cover-density rank with OR terms, plus exact cosine distance in pgvector. SQLite uses FTS5 BM25 and a normalized dot product. Exact vector scans suit this cohort size. Benchmark approximate indexes before scaling up.
4. Hybrid retrieval combines the top 50 lexical and vector candidates using reciprocal rank fusion. Each appearance contributes 1/(60 + one-based rank). Break ties by source key. A missing branch contributes zero. No cross-encoder was used. Search returns historical identifiers, source links, priority tags, cosine similarity when available and rank scores. A high rank alone cannot establish a job requirement.

## REST usage

POST JSON to /api/v1/career unless sending raw document bytes. In another terminal run

```powershell
$api = "http://127.0.0.1:8000/api/v1/career"
Invoke-RestMethod -Method Post -Uri "$api/search" -ContentType application/json -Body '{"query":"statistical analysis","method":"hybrid","filters":{"state":"DC","minimum":90000},"k":5}'
Invoke-RestMethod -Method Post -Uri "$api/ask" -ContentType application/json -Body '{"question":"How many postings mention Python?","filters":{"occupation":"Data Scientist"}}'
Invoke-RestMethod -Method Post -Uri "$api/match" -ContentType application/json -Body '{"text":"Python and SQL. Five years of experience."}'
Invoke-RestMethod -Method Post -Uri "$api/upload/pdf" -ContentType application/pdf -InFile .\resume.pdf
```

| Route suffix | Supported input |
|---|---|
| /search | query, method (lexical, vector, hybrid), filters and k from 1 through 20 |
| /match | pasted text, filters and k |
| /upload/pdf or /upload/docx | raw file body, filters as query parameters |
| /ask | question, optional filters and optional pasted resume for matching or learning |
| /prediction | [Phase 6 posting schema and artifact setup](salary-models.md). Add --group ml to the API command. Only the reviewed proxy has evidence. Base pay remains withheld. |

Filters are state abbreviation, occupation, seniority, arrangement (remote, hybrid, onsite or Unknown), start and end ISO dates, minimum and maximum annual USD midpoints. Bounds are inclusive. Matching is exact. All work arrangements were unknown in this release. A remote-only filter yielding no evidence cannot establish the absence of remote work.

### Grounding and resume privacy

The copilot deliberately supports bounded questions. Examples include “compare occupations”, “top skills”, “median salary”, “requirements for SQL”, “what jobs require Python”, “demand for Tableau”, “adjusted salary association for Python”, “match my resume” and “what should I learn”. Use the filters object for geography and dates. Outside this grammar, unsupported groups and unavailable estimates produce abstention. An empty search is distinct from a labor market estimate.

The tool layer uses bound SQLAlchemy predicates, distinct posting counts, grouped counts and interpolated order statistics from sorted salary observations. Salary summaries require five usable ranges. Adjusted estimates come only from the immutable Phase 5 release with its original filters. Predictions include the reviewed model's training coverage. Skill questions combine SQL counts with hybrid candidates and confirm the requested tag before generating a cited answer. Unspecified mentions remain distinct from requirements.

Resume parsing runs in memory without temporary files, resume records or reusable resume vectors. PDF requires a readable text layer and at most 12 pages. DOCX reading is limited to the document XML, 256 archive members and eight million uncompressed bytes. Scans, encrypted PDFs and complex layouts can fail or lose information. The parser is not a hardened document sandbox. Isolate it before accepting public uploads.

Only canonical technical skill tags form the local resume embedding. The semantic query is capped at 400 characters. The full tag set contributes to overlap. No personal identifiers, protected traits, employer histories, degrees or duration mentions are supplied as resume ranking fields. Duration matches are displayed for manual comparison and can refer to unrelated periods. This design cannot eliminate errors in automatic tags or biases in the job corpus.

A candidate needs at least one explicit skill overlap. Weight required, preferred and unspecified skills by 3, 2 and 1 respectively, keeping the strongest priority per skill. Combine weighted coverage at 0.65 and cosine similarity at 0.35. Report missing required and preferred mentions separately. Learning priorities sort by number of required gaps, then total supporting ads, then name. Verify each linked posting. Scores are ranking signals, never hiring probabilities.

### Boundaries and provider configuration

- Search and copilot use read-only transactions. PostgreSQL rejects reader accounts with write privileges on either search table. SQLite query-only mode is scoped to a request. No model receives SQL or credentials.
- The default extractive generator assembles answers deterministically. The optional local and OpenAI adapters may order evidence indices only. They receive a canonical skill and enumerated taxonomy tags. They never receive raw prompts, descriptions or resumes. Unknown keys, malformed outputs, repeated IDs and out-of-range references fail validation. Application code controls all claims and arithmetic.
- SKILLPULSE_CAREER_PROVIDER defaults to extractive. The local option uses a loopback OpenAI-compatible chat server on port 11434 with SKILLPULSE_CHAT_MODEL. The openai option requires explicit paid-use approval, SKILLPULSE_ALLOW_LLM=yes, a configured model and OPENAI_API_KEY. Leave disabled by default. The request sets store=false and caps output at 128 tokens. Unverified external cost is returned as null. No external provider was called in evaluation.
- Combined prediction and career traffic is capped at 30 requests per rolling minute per process. File bodies are capped at 2,000,000 bytes, JSON at 128,000 bytes and extracted resume text at 30,000 characters. Logs use route templates, status and error types. Avoid request-body logging at proxies. The limiter is local and shared across callers. Internet-facing deployment still requires authentication, distributed quotas and abuse monitoring.
