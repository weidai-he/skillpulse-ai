# SkillPulse AI — Global Project Instructions

Act as a senior data scientist, AI engineer, machine learning engineer, data engineer, and full-stack software engineer.

Build SkillPulse AI, a production-oriented U.S. Data Science & AI Labor Market Intelligence Platform.

This project is intended to serve as a flagship GitHub portfolio project for applications to Data Scientist, AI Engineer, Machine Learning Engineer, and Applied Scientist positions in the United States.

## Project Scope

Analyze only United States job postings.

### Include

- All 50 U.S. states.
- Washington, D.C.
- Remote positions explicitly available to U.S.-based candidates.

### Exclude

- International job postings.
- Positions without verified U.S. eligibility from official market statistics.
- U.S. territories unless explicitly enabled in a future configuration.
- Duplicate job advertisements.

### Target occupations

- Data Scientist
- Data Analyst
- Machine Learning Engineer
- AI Engineer
- Applied Scientist
- Data Engineer
- Research Scientist
- Business Intelligence Analyst

All compensation must be represented in USD.

Use U.S. geographic identifiers, state abbreviations, metropolitan statistical areas, and standardized occupation classifications where appropriate.

## Technology Stack

- Python 3.12
- uv
- FastAPI
- PostgreSQL
- pgvector
- SQLAlchemy 2.0
- Alembic
- Pandas
- Polars
- NumPy
- SciPy
- Statsmodels
- Scikit-learn
- XGBoost
- SHAP
- spaCy
- Hugging Face Transformers
- Sentence Transformers
- OpenAI API
- MLflow
- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- Recharts
- Docker
- GitHub Actions
- Pytest
- Ruff
- mypy

Introduce optional dependencies only when required by an implemented feature.

## Python Environment Rules

Use uv as the exclusive Python project and dependency management tool.

- Use `pyproject.toml`.
- Maintain `uv.lock`.
- Maintain `.python-version`.
- Use uv-managed virtual environments.
- Use `uv add` to install project dependencies.
- Use `uv add --dev` for development dependencies.
- Use `uv sync --locked` for reproducible installation.
- Use `uv run` to execute Python commands.
- Use dependency groups for optional ML, NLP, and development dependencies where appropriate.

Do not use Conda, Poetry, Pipenv, or manually maintained `requirements.txt` files.

Use a uv workspace if multiple independently packaged Python components become necessary. Prefer a single Python project initially to avoid unnecessary complexity.

## Engineering Standards

- Use modular, maintainable architecture.
- Prefer simple working implementations over premature abstractions.
- Use Python type hints.
- Use strict TypeScript.
- Use structured logging.
- Implement meaningful automated tests.
- Document architecture decisions.
- Keep secrets in environment variables.
- Never commit credentials or private data.
- Do not provision paid services without approval.

## Scientific Integrity

Never fabricate recruitment statistics, datasets, model performance, statistical results, or evaluation metrics.

Clearly distinguish real data from synthetic demonstration data.

Never combine synthetic and real observations in official research results.

Preserve data provenance, source coverage, and collection timestamps.

Distinguish statistical associations from causal effects.

Do not claim that learning a particular skill causes higher compensation based only on observational data.

Do not report historical skill inflation without comparable longitudinal job posting data.

## Workflow

### Before implementing any phase

1. Read `AGENTS.md`.
2. Inspect the current repository.
3. Review the implementation roadmap.
4. Identify dependencies and risks.
5. Preserve existing working functionality.

### After implementing any phase

1. Run relevant tests.
2. Run linting and type checks.
3. Fix discovered errors.
4. Update documentation.
5. Update the implementation roadmap.
6. Report actual test results.
7. Identify blockers and limitations.
8. Stop before beginning the next phase.

Do not claim that unexecuted tests passed.

Do not claim that incomplete features are functional.

All user-facing application content, source code comments, technical documentation, and GitHub documentation should be written in professional English.
