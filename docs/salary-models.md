# Salary model cards and operating guide

All availability statements here refer to the federal-1560-2024-25 training release. The [21 later private base observations](final-research-conclusion.md) remain outside both model targets.

## Base salary — no model released

Intended outcome is the midpoint of a verified annual employer base salary range in USD. Require both bounds, positive ordered finite values, annual unit and explicit base classification. Exclude estimated pay, total compensation, nonannual pay, unpaid jobs and unknown basis. A midpoint can be far from an eventual offer, especially for ranges spanning multiple grades. No records in the screened federal study meet all requirements. No base performance, artifact or validated interval exists. Requests default to base and fail closed until an eligible reviewed model is configured.

## Advertised range proxy — research only

The separate unknown-basis experiment uses the same eligibility rules except that it requires unknown basis. It cannot pool base and unknown labels. The input is a historical U.S. posting, never a worker profile. The model does not forecast changes in pay levels. Do not use it for offers, hiring, financial planning or current national estimates.

**Only 9 of 27 test records met the API support thresholds.** [Reported performance](phase6.md) covers all 27, including unseen categories. The served subset is too small for a credible separate validation. XGBoost has weak aggregate explanatory performance, poor subgroup coverage and no validated interval. Hold production deployment. Collect independently documented base ranges covering multiple employers, occupations and periods, then validate on a new untouched cohort before reconsidering release.

## Feature contract

- Categoricals include occupation, state, region, title seniority, arrangement, structured experience band and calendar quarter. Industry was unavailable. Experience and arrangement provide no variation here.
- Remove sentences with compensation, grade and monetary patterns before rule extraction. Only degree presence and fixed skill indicators pass from text. No raw text, embeddings, pay fields, identifiers, employer labels or unrestricted numbers enter the model. Conservative filtering can remove genuine skills.
- Allowed skills are Python, SQL, R, Machine learning, Data visualization, Tableau, SAS, Natural language processing, AWS, Spark, Statistics and Regression. Omission means no detected mention.
- Fit one-hot encoders and binary scaling on each training partition. Pool levels below five observations and drop the first category. Unseen levels map to a pooled category if present, otherwise the reference encoding. Scikit-learn reports these during offline evaluation. State and region can be redundant. Linear coefficients are unsuitable for interpretation.
- The local median falls back from occupation/state to occupation to global. The learned candidates use ordinary least squares, Ridge (10), Elastic Net (500, L1 ratio 0.95), 200 forest trees with minimum leaf size five and 100 depth-three boosted trees with learning rate 0.04 and minimum child weight five.
- TreeSHAP uses tree path statistics. Linear SHAP uses encoded fit rows as background. Contributions refer to encoded columns, including absent and pooled levels. They describe model behavior only.

## Running locally

Use the [Phase 5 study inputs](phase5.md) and execute from the repository root in PowerShell. The local database, artifacts and MLflow store are excluded from Git. No paid tracking service is needed.

```powershell
uv sync --locked --group ml
$env:SKILLPULSE_DATABASE_URL = "sqlite:///data/processed/intake.sqlite"
# The strict command exits with an eligibility error on the federal cohort.
uv run --locked --group ml python -m skillpulse.ml train --target base
# Explicit alternative research outcome
uv run --locked --group ml python -m skillpulse.ml train --target proxy
uv run --locked --group ml python -m skillpulse.ml evaluate --target proxy
uv run --locked --group ml mlflow ui --backend-store-uri sqlite:///models/experiments.db --host 127.0.0.1
```

For a reviewed file source, configure the Phase 4 research allowlist, ingest real records and prepare their text. Supply the same `--dataset NAME --target base` to both commands. This protocol assumes a 2024 development cohort and a 2025 or later holdout. It requires at least 80/20/10/20 rows after purging in training, validation, calibration and test, respectively, plus ten per rolling fold side. Revise the predefined dates before studying different periods. Do not optimize on this holdout.

Training writes a frozen bundle under `models/<target>/<dataset fingerprint>/`. Evaluation requires that fingerprint, writes per-model pipelines, SHAP figures, evaluation JSON and a review bundle, and logs seven MLflow runs including parameters, model artifacts, feature names, dataset metadata, fold MAEs and validation/test metrics. Repeated evaluations create new runs. Dataset fingerprints include the cohort snapshot and prediction frame. Artifact hashes identify individual serialized builds and can change on reserialization. Keep local model directories private. Load only trusted joblib files.

## API smoke test

The endpoint is disabled without an explicit artifact and matching SHA-256. Set these in the server process environment after reviewing the evaluation and verifying the printed digest. The example selects the original local research build. Replace the path and digest together after a new build.

```powershell
$env:SKILLPULSE_PROXY_MODEL="models/proxy/0f56045ffc2234497fbbe3cdf848a34939cb60290eee8da21e10785a910bdbc7/review.joblib"
$env:SKILLPULSE_PROXY_MODEL_SHA256="37e09f0895b806130e331f70f19ee09b5e1908be56eef47188c04d63412097cd"
uv run --locked --group ml uvicorn skillpulse.api.main:app --host 127.0.0.1
```

In a second PowerShell terminal run

```powershell
$body = '{"target":"proxy","occupation":"Data Scientist","state":"DC","quarter":1,"degree":true,"skills":["Python","SQL"]}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/predictions/salary -ContentType application/json -Body $body
```

The response includes USD midpoint, nullable interval, top five SHAP contributions, remaining contribution, reference value, artifact version and scope warnings. Optional seniority, experience and arrangement default to Unknown. Require at least five fit rows for the occupation/state pair and for each supplied or derived feature level. Invalid or unsupported requests return 422. Missing, unreviewed or incompatible models return 503. The base configuration uses SKILLPULSE_BASE_MODEL and SKILLPULSE_BASE_MODEL_SHA256 and also requires beating both baselines. A digest verifies bytes against a trusted value. It cannot establish the safety of an untrusted file.
