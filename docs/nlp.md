# Phase 3 operator guide

See the [evaluation report](nlp-evaluation.md) and [annotation guide](annotation.md).
Start in the repository root. Use an isolated database for each origin.
Upgrade every application database to revision 0003. The examples use PowerShell.

## Reproduce the offline development run

```powershell
uv sync --locked
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/demo/nlp.sqlite"
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.nlp fixtures --dataset nlp-v1 --origin synthetic
uv run --locked python -m skillpulse.nlp extract --dataset nlp-v1 --origin synthetic
uv run --locked python -m skillpulse.nlp evaluate --dataset nlp-v1 --origin synthetic
uv run --locked uvicorn skillpulse.api.main:app --no-access-log
```

Use the version returned by extract. The new GET endpoints are read-only and
limited to synthetic intake. The skill summary counts distinct observations.
The detail route takes the ETL observation ID. The following ID applies to
a fresh fixture database.

- [Skill summary](http://127.0.0.1:8000/api/v1/requirements/skills?dataset=nlp-v1&version=v1.2%2Fspacy-3.8.21&method=rules)
- [Evidence for observation 1](http://127.0.0.1:8000/api/v1/requirements/jobs/1?dataset=nlp-v1&version=v1.2%2Fspacy-3.8.21&method=rules)

The Phase 1 dashboard seed is a different dataset. Its assigned skills are
never treated as extracted evidence. The NLP fixture loader generates temporary
CSV and Parquet files from the versioned synthetic cases, then runs Phase 2
validation and deduplication.

## Private texts and human review

First ingest the [Phase 2 federal window](intake.md). The explicit fetch flag
requests the same series and date window from the
[USAJOBS Announcement Text API](https://developer.usajobs.gov/api-reference/get-api-announcementtext).
Only accepted IDs are linked. Use smaller windows if a response is paginated.
Selected fields include summary, duties, qualifications and education when
present as strings. The original text can contain HTML. For other authorized
CSV or Parquet sources, include a description column and omit the fetch flag.
Use a new snapshot and dataset if prior imports discarded descriptions.
Listings without text are counted and skipped. Adzuna text is not collected.

```powershell
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
uv run --locked alembic upgrade head
uv run --locked python -m skillpulse.nlp prepare --dataset federal-jan24 --origin real --fetch-federal
uv run --locked python -m skillpulse.nlp extract --dataset federal-jan24 --origin real
uv run --locked python -m skillpulse.nlp evaluate --dataset federal-jan24 --origin real
uv run --locked python -m skillpulse.nlp annotate --dataset federal-jan24 --origin real --annotations data/processed/review-new.jsonl
```

Annotation export refuses to overwrite an existing file. After independent
review and adjudication, run the following command with the consensus file.

```powershell
uv run --locked python -m skillpulse.nlp evaluate --dataset federal-jan24 --origin real --annotations data/processed/consensus.jsonl
```

## Extraction methods

**Rules** use a blank English spaCy tokenizer, PhraseMatcher, longest matching
aliases, regular expressions, nearby qualification cues and explicit negative
contexts. Evidence offsets refer to the stored document. A null confidence
means no calibrated probability is available.

**Transformer** uses the optional uv group and an existing, reviewed local
safetensors directory. The adapter targets the B/I/O schema of
[JobBERT skill extraction](https://huggingface.co/jjzha/jobbert_skill_extraction).
Verify rights before use. Supply tokenizer, configuration and model files
yourself for an approved deployment. Loading is offline with remote code
disabled. Sliding token windows overlap by 32 tokens. Whole predicted spans
must normalize to a known alias. The mean token score is uncalibrated.
Other requirement kinds and priority use shared rules. The version includes
a digest of the local checkpoint and tokenizer files.

```powershell
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/demo/nlp.sqlite"
uv run --locked --group transformer python -m skillpulse.nlp extract --dataset nlp-v1 --origin synthetic --method transformer --model models/jobbert
uv run --locked --group transformer pytest -q
```

**LLM** uses an injectable provider. The OpenAI adapter requests
[structured JSON](https://developers.openai.com/api/docs/guides/structured-outputs)
and validates types, positive offsets, exact evidence and known skill names.
Check approval, model availability, provider policy and budget before any call.
Supply OPENAI_API_KEY and SKILLPULSE_ALLOW_LLM=yes in the process environment
only after authorization. Real text requires separate permission and
SKILLPULSE_ALLOW_EXTERNAL_TEXT=yes. Use an approved pinned model ID and
`--method llm --model MODEL_ID --limit 1` on the extract command. Pass
`--rates INPUT OUTPUT` in USD per million tokens for a rate-based estimate.
Cost is unknown when prices are absent or calls are retried. Up to three
attempts can incur charges. No LLM is called during evaluation or API reads.

## Persistence and failure handling

The document table links immutable text and SHA-256 digests to observations.
Each method/version/document has one run. A successful commit stores latency,
usage, estimated provider charge when available and mentions with evidence.
The CLI processes up to 100 new documents per invocation by default.
Use one worker per dataset and version. Repeat until no new work remains.
Failed runs retain a redacted error class. Explicit `--retry-failed` replaces
the prior failed attempt, so preserve cost logs separately. Review provider
billing before retrying. The current implementation reads the eligible text
cohort into memory. Benchmark and paginate before large-scale deployment.

Evaluation groups runs by method and version against the same document manifest.
Incomplete groups receive completion counts only. Real inputs without consensus
receive latency, cost and output counts only. Skill scores use exact
(document, canonical skill, priority) sets. Repeated mentions collapse within
each set. Evidence validation and tests cover non-skill outputs. Their semantic
accuracy and span-level accuracy remain unevaluated.
