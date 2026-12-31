FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.15 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1 PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --group ai --no-dev --no-install-project
COPY src ./src
COPY migrations ./migrations
COPY docs/phase6-evaluation.json docs/retrieval-postgres.json docs/career-evaluation.json docs/nlp-evaluation.md ./docs/
COPY docs/research-audit.json ./docs/
COPY alembic.ini .
RUN uv sync --locked --group ai --no-dev --no-editable
USER 10001:10001
EXPOSE 8000
CMD ["uv","run","--no-sync","uvicorn","skillpulse.api.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
