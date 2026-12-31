"""Synthetic integration scenarios for checkpoint and dataset boundaries."""

from pathlib import Path

import pytest
from sqlalchemy import create_engine

from skillpulse.ingestion.pipeline import ingest, report
from skillpulse.ingestion.sources import local_file
from skillpulse.ingestion.store import metadata


def test_file_checkpoint_and_origins() -> None:
    db = create_engine("sqlite://")
    metadata.create_all(db)
    path = Path(__file__).parent / "fixtures" / "synthetic.csv"

    def run(snapshot: str) -> int:
        return ingest(
            db,
            local_file(path, 2),
            source="file:fixture",
            dataset="test",
            synthetic=True,
            snapshot=snapshot,
            parameters={},
            max_pages=1,
        )

    first = run("one")
    assert report(db, "test", True)["complete"] is False
    assert first == run("one") == run("one")
    first_report = report(db, "test", True)
    assert first_report["complete"] and first_report["total_collected"] == 4
    run("two")
    run("two")
    result = report(db, "test", True)
    assert result["total_collected"] == 8
    assert result["accepted"] == 2 and result["duplicates"] == 2
    assert result["missing_experience_rate"] == 0.5
    assert result["missing_annual_usd_rate"] == 0.5
    with pytest.raises(ValueError, match="changed"):
        ingest(
            db,
            local_file(path),
            source="file:fixture",
            dataset="test",
            synthetic=True,
            snapshot="one",
            parameters={"revision": 2},
        )
    db.dispose()


def test_benchmark_isolation() -> None:
    db = create_engine("sqlite://")
    metadata.create_all(db)
    ingest(
        db,
        lambda _: (
            [
                {
                    "series": "15-2051",
                    "period": "fixture",
                    "payload": {"median_annual_usd": "125000"},
                }
            ],
            "",
        ),
        source="oews",
        dataset="test",
        synthetic=True,
        snapshot="demo",
        parameters={},
        reference=True,
    )
    r = report(db, "test", True)
    assert r["references"] == 1 and r["total_collected"] == 0
    assert r["missing_salary_rate"] is None
    db.dispose()
