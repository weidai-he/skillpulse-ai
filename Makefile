.PHONY: check sync lint typecheck test migrate seed api

.DEFAULT_GOAL := check

check: lint typecheck test

sync:
	uv sync --locked

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .

typecheck:
	uv run --locked mypy src tests

test:
	uv run --locked pytest

migrate:
	uv run --locked alembic upgrade head

seed: migrate
	uv run --locked python -m skillpulse.db.seed

api:
	uv run --locked uvicorn skillpulse.api.main:app --no-access-log
