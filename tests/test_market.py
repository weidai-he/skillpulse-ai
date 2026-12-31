from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError

from skillpulse.api.main import create_app
from skillpulse.core.config import load_settings
from skillpulse.db import schema as s
from skillpulse.db.connection import connect
from skillpulse.db.seed import DATASET, ROLES, seed


@pytest.fixture
def engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv(
        "SKILLPULSE_DATABASE_URL", f"sqlite:///{tmp_path / 'test.sqlite'}"
    )
    db = connect()
    yield db
    db.dispose()


def test_separate_demo_readiness(
    engine: Engine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    command.upgrade(Config("alembic.ini"), "head")
    url = f"sqlite:///{tmp_path / 'demo.sqlite'}"
    monkeypatch.setenv("SKILLPULSE_DEMO_DATABASE_URL", url)
    app = create_app(engine)
    with TestClient(app) as client:
        assert client.get("/api/v1/ready").status_code == 503
        monkeypatch.setenv("SKILLPULSE_DATABASE_URL", url)
        command.upgrade(Config("alembic.ini"), "head")
        with app.state.demo_engine.begin() as conn:
            seed(conn)
        assert client.get("/api/v1/ready").status_code == 200
        assert client.get("/api/v1/market/summary").json()["postings"] == 3626


def test_unmigrated(engine: Engine) -> None:
    with TestClient(create_app(engine)) as client:
        assert client.get("/api/v1/health").status_code == 200
        error = client.get("/api/v1/ready")
        assert error.status_code == 503
        assert error.json() == {"detail": "Database unavailable"}


def test_invalid_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SKILLPULSE_DATABASE_URL", "mysql://secret@localhost/test")
    with pytest.raises(ValueError) as error:
        load_settings()
    assert "secret" not in str(error.value)


def test_constraints_and_replay(engine: Engine) -> None:
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    with engine.begin() as c:
        assert seed(c)
        assert not seed(c)
        count = c.scalar(select(func.count()).select_from(s.jobs))
        assert count == 3626
        assert (
            c.scalar(
                select(func.count())
                .select_from(s.jobs.join(s.runs).join(s.datasets))
                .where(s.datasets.c.is_synthetic.is_(True))
            )
            == count
        )
        row = dict(c.execute(select(s.jobs)).mappings().first() or {})
        del row["id"]
        for stmt in [
            s.jobs.insert().values(**row),
            s.locations.insert().values(state="PR"),
            s.links.insert().values(job_id=-1, skill_id=1),
        ]:
            with pytest.raises(IntegrityError), c.begin_nested():
                c.execute(stmt)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with engine.connect() as c:
        assert c.scalar(select(func.count()).select_from(s.jobs)) == 0


def test_api_totals_and_isolation(engine: Engine) -> None:
    command.upgrade(Config("alembic.ini"), "head")
    base = "/api/v1/market/"
    with TestClient(create_app(engine)) as client:
        assert client.get("/api/v1/ready").status_code == 200
        assert base + "summary" in client.get("/openapi.json").json()["paths"]
        assert client.get(base + "summary").json()["median_usd"] is None
        with engine.begin() as c:
            seed(c)
        summary = client.get(base + "summary").json()
        assert summary["is_synthetic"] and summary["dataset"] == DATASET
        assert summary["median_usd"] == 140000 and summary["postings"] == 3626
        assert sum(r["count"] for r in summary["monthly"]) == summary["postings"]
        for metric, size in [
            ("states", 51),
            ("occupations", len(ROLES)),
            ("salaries", 8),
        ]:
            rows = client.get(base + metric).json()["items"]
            assert len(rows) == size
            assert sum(r["count"] for r in rows) == summary["postings"]
        assert client.get(base + "skills?limit=1").json()["items"] == [
            {"label": "Python", "count": 1942}
        ]
        assert client.get(base + "skills?limit=0").status_code == 422
        assert client.get(base + "summary?state=PR").status_code == 422
        assert client.get(base + "summary?state=CA").json()["postings"] == 430
        with engine.begin() as c:
            c.execute(
                s.jobs.update().where(s.jobs.c.id == 1).values(geo_verified=False)
            )
        assert client.get(base + "summary").json()["postings"] == 3625
        with engine.begin() as c:
            c.execute(s.datasets.update().values(is_synthetic=False))
        for metric in ["skills", "states", "salaries", "occupations"]:
            assert client.get(base + metric).json()["items"] == []
        assert client.get(base + "summary").json()["postings"] == 0
