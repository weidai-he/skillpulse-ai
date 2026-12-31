"""Offline Phase 11 contracts. Everything here uses disposable fixture databases."""

import json
from datetime import date
from pathlib import Path

import httpx
import polars as pl
import pytest
import sqlalchemy as sa

from skillpulse.analytics.cohort import cohort
from skillpulse.ingestion.ats import Board, Network, reader
from skillpulse.ingestion.pipeline import ingest
from skillpulse.ingestion.private import (
    FIELDS,
    fingerprint,
    history,
    ledger,
    process,
    quality,
)
from skillpulse.ingestion.sources import Row
from skillpulse.ingestion.store import metadata
from skillpulse.processing.private import place, prepare, tiers

DAY = date(2026, 1, 1)
GRANT = "written-grant:test-only"
DATA = "private-v1-2026-01-01"


def board(provider: str = "lever") -> Board:
    return Board(
        company="Fixture",
        sector="Private",
        industry="Technology",
        careers_url="https://example.org",
        provider=provider,
        board="test",
        verification="official",
        checked_at=None,
        enabled=True,
        restrictions=GRANT,
        collection="direct",
    )


def item(**kw: object) -> Row:
    return {
        **dict.fromkeys(FIELDS),
        "ats_type": "lever",
        "company": "Fixture",
        "ats_id": "a",
        "url": "https://example.org/a",
        "location": "Austin, TX",
        "title": "Data Analyst",
        "country_iso": "US",
        "posted_at": "2025-01-01",
        "fetched_at": "2026-01-01",
        **kw,
    }


def test_retry_and_page(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []
    monkeypatch.setattr("skillpulse.ingestion.ats.time.sleep", waits.append)
    events = [
        httpx.Response(429, headers={"Retry-After": "7"}),
        httpx.Response(
            200,
            json=[
                {
                    "text": "Data Analyst",
                    "id": "a",
                    "categories": {"location": "Austin, TX"},
                    "hostedUrl": "https://example.org/a",
                }
            ],
        ),
        httpx.Response(200, json=[]),
    ]
    with httpx.Client(
        transport=httpx.MockTransport(lambda req: events.pop(0))
    ) as client:
        net = Network(client)
        with pytest.raises(PermissionError):
            reader(net, board())
        page = reader(net, board(), grant=GRANT, limit=1)
        rows, cursor = page("")
        assert cursor == "1" and rows[0]["posted_at"] is None and 7 in waits
        assert page(cursor) == ([], "")


def test_transport_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("skillpulse.ingestion.ats.time.sleep", lambda _: None)

    def fail(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("fixture")

    with (
        httpx.Client(transport=httpx.MockTransport(fail)) as client,
        pytest.raises(RuntimeError),
    ):
        reader(Network(client), board(), grant=GRANT)("")


@pytest.mark.parametrize("provider", ["ashby", "greenhouse"])
def test_listed_and_invalid(provider: str) -> None:
    jobs: list[Row] = (
        [
            {"id": "z", "isListed": False},
            {
                "id": "b",
                "title": "AI Engineer",
                "location": "Remote US",
                "isListed": True,
                "jobUrl": "https://example.org/b",
            },
        ]
        if provider == "ashby"
        else [
            {
                "id": 1,
                "title": "AI Engineer",
                "location": {"name": "Austin, TX, USA"},
                "absolute_url": "https://example.org/b",
                "pay_input_ranges": [
                    {"min_cents": 5000, "max_cents": 6000, "currency_type": "USD"}
                ],
            }
        ]
    )
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, json={"jobs": jobs})
        )
    ) as client:
        result = reader(Network(client), board(provider), grant=GRANT)("")
        assert len(result[0]) == 1 and result[0][0]["title"] == "AI Engineer"
        if provider == "greenhouse":
            assert result[0][0]["components"][0]["minimum"] == 50
        jobs[:] = [{}]
        with pytest.raises(ValueError):
            reader(Network(client), board(provider), grant=GRANT)("")


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("Remote", "ambiguous"),
        ("Remote - US", "verified"),
        ("San Juan, PR", "ambiguous"),
        ("Boston, MA; Dallas, TX", "multi_location"),
        ("Washington, D.C.", "verified"),
    ],
)
def test_geo(location: str, expected: str) -> None:
    assert place(item(location=location))[0] == expected
    assert place(item(location=location, country_iso="GB"))[0] == "international"
    assert (
        place(item(locations=json.dumps([{"country_iso": "CA"}])))[0] == "international"
    )


def test_screen_and_salary() -> None:
    assert (
        prepare(item(title="Sales Data Analyst"), board(), DAY)["status"]
        == "excluded_title"
    )
    assert (
        prepare(item(title="Analytics Associate"), board(), DAY)["status"]
        == "review_title"
    )
    assert prepare(item(posted_at=None), board(), DAY)["status"] == "unknown_date"
    assert prepare(item(), board(), DAY)["status"] == "accepted"
    assert (
        tiers({"description": "Base salary USD 50-60/hour"})[0]["annual_min_usd"]
        == "104000"
    )
    pay = {
        "kind": "base_salary",
        "currency": "USD",
        "source_label": "Base salary",
        "minimum": 90000,
        "maximum": 110000,
        "period": "YEAR",
    }
    parts = tiers(
        {
            "components": [
                {**pay, "tier": "WA"},
                {**pay, "tier": "CA"},
                {"kind": "bonus"},
                {"kind": "equity"},
            ]
        }
    )
    assert len(parts) == 4 and parts[1]["tier"] == "CA" and parts[0]["basis"] == "base"
    assert "annual_min_usd" not in parts[2]
    assert (
        tiers({"components": [{**pay, "currency": "CAD"}]})[0]["annual_min_usd"] is None
    )


def test_daily_isolation(tmp_path: Path) -> None:
    engine = sa.create_engine("sqlite://")
    metadata.create_all(engine)
    path = tmp_path / "sample.parquet"

    def load(provider: str, rows: list[Row], day: date = DAY) -> None:
        pl.DataFrame(rows).write_parquet(path)
        process(engine, f"private-v1-{day}", day, provider, path, [board(provider)])

    load("greenhouse", [item(ats_type="greenhouse")])
    load("lever", [item(), item(ats_id="b", title="Data Analyst I")])
    rows = ledger(engine, DATA)
    assert quality(rows)["unique"] == 1
    assert rows[1].status == "duplicate_exact" and rows[2].status == "duplicate_near"
    load("lever", [item(), item(ats_id="b", title="Data Analyst I")])
    assert len(ledger(engine, DATA)) == 3
    with pytest.raises(LookupError):
        cohort(engine, dataset=DATA)
    h = fingerprint(rows)
    ingest(
        engine,
        lambda _: (
            [{"series": "private-v1", "period": str(DAY), "payload": {"hash": h}}],
            "",
        ),
        source="private-review",
        dataset=DATA,
        synthetic=False,
        snapshot=str(DAY),
        parameters={},
        reference=True,
    )
    assert len(cohort(engine, dataset=DATA)[0]) == 1
    load(
        "lever",
        [item(salary_min=100000, salary_currency="USD", salary_period="YEAR")],
        date(2026, 1, 2),
    )
    versions = history(engine)["stapply:lever/test/a"]["events"]
    assert len(versions) == 2 and versions[0]["version"] != versions[1]["version"]

    def fail(_: str) -> tuple[list[Row], str]:
        raise RuntimeError

    with pytest.raises(RuntimeError):
        ingest(
            engine,
            fail,
            source="stapply:lever",
            dataset="private-v1-2026-01-03",
            synthetic=False,
            snapshot="2026-01-03",
            parameters={},
        )
    assert history(engine)["stapply:lever/test/a"]["events"] == versions
    assert fingerprint(ledger(engine, DATA)) == h
