"""All inputs are synthetic, including mock federal API responses."""

import io
import json
import zipfile
from collections.abc import Iterator
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import polars as pl
import pytest
from sqlalchemy import Engine, create_engine, select

from skillpulse.db.schema import STATES
from skillpulse.db.seed import ROLES
from skillpulse.ingestion.benchmarks import CPI, cpi, oews, onet
from skillpulse.ingestion.pipeline import ingest, normalize, report
from skillpulse.ingestion.sources import Client, Page, Row, adzuna, historic, local_file
from skillpulse.ingestion.store import metadata, records
from skillpulse.processing.normalize import NAMES, classify

ROW: Row = {
    "title": "Senior Data Scientist",
    "company": "Demo",
    "external_id": "001",
    "posted_on": "2024-01-01",
    "country": "US",
    "state": "NY",
    "salary_min": 50,
    "period": "hourly",
    "currency": "USD",
    "basis": "base",
    "salary_source": "employer",
}
FILE = Path(__file__).parent / "fixtures" / "synthetic.csv"


@pytest.fixture
def engine() -> Iterator[Engine]:
    db = create_engine("sqlite://")
    metadata.create_all(db)
    yield db
    db.dispose()


@pytest.mark.parametrize(
    ("fields", "status"),
    [
        ({"country": "Mexico"}, "international"),
        ({"country": "Canada", "state": "CA"}, "international"),
        ({"country": "ZZ"}, "ambiguous"),
        ({"state": "PR"}, "territory"),
        ({"country": ""}, "ambiguous"),
        ({"state": "D.C."}, "accepted"),
        ({"mode": "remote", "state": ""}, "ambiguous"),
        ({"title": "Data Scientist - Remote"}, "ambiguous"),
        ({"mode": "remote", "state": "", "country": "", "remote_us": True}, "accepted"),
        ({"mode": "remote", "remote_us": False}, "ambiguous"),
        ({"county_fips": "06075"}, "ambiguous"),
        ({"company": ""}, "invalid"),
        ({"salary_max": 30}, "invalid"),
        ({"posted_on": "bad"}, "invalid"),
        ({"title": "Accountant"}, "other_title"),
    ],
)
def test_decisions(fields: Row, status: str) -> None:
    assert normalize(ROW | fields, {})["status"] == status


def test_geography() -> None:
    for name, state in zip(NAMES, STATES, strict=True):
        assert (
            normalize(ROW | {"state": name}, {})["payload"]["location"]["state"]
            == state
        )
    place = normalize(
        ROW | {"county_fips": "36061", "city": " NEW   YORK ", "mode": "on-site"},
        {"36061": ("35620", "New York")},
    )["payload"]["location"]
    assert (place["msa"], place["city"], place["mode"]) == (
        "35620",
        "New York",
        "onsite",
    )


def test_titles() -> None:
    for name in ROLES:
        assert classify("Senior " + name.upper() + " II") == name
    assert classify("ML-Engineer") == "Machine Learning Engineer"
    assert classify("BI analyst") == "Business Intelligence Analyst"
    assert classify("Data Scientist / Data Analyst") is None
    assert normalize(ROW, {})["payload"]["onet"] == "15-2051.00"


def test_salary() -> None:
    p = normalize(ROW, {})["payload"]
    assert p["input"]["title"] == ROW["title"]
    assert p["salary"]["annual_min_usd"] == "104000"
    assert p["salary"]["annual_max_usd"] is None
    unsupported: list[Row] = [
        {"currency": "EUR"},
        {"period": "day"},
        {"salary_min": None},
    ]
    for fields in unsupported:
        assert (
            normalize(ROW | fields, {})["payload"]["salary"]["annual_min_usd"] is None
        )
    est = normalize(
        ROW | {"period": "month", "salary_source": "estimate", "basis": "total"}, {}
    )["payload"]
    assert (
        est["salary"]["annual_min_usd"] == "600"
        and est["salary"]["confidence"] == "low"
    )


def test_files(tmp_path: Path) -> None:
    first, cursor = local_file(FILE, 2)("")
    assert len(first) == 2 and cursor == "2"
    path = tmp_path / "test.parquet"
    pl.read_csv(FILE, infer_schema=False).write_parquet(path)
    assert local_file(path, 2)(cursor) == local_file(FILE, 2)(cursor)
    pl.DataFrame({"wrong": [1]}).write_parquet(path)
    with pytest.raises(ValueError, match="required"):
        local_file(path)


def test_recovery(engine: Engine) -> None:
    calls = []

    def pages(cursor: str) -> Page:
        calls.append(cursor)
        if not cursor:
            return [ROW], "second"
        if len(calls) == 2:
            raise TimeoutError
        return [
            ROW,
            ROW | {"external_id": "002"},
            ROW | {"external_id": "003", "title": "Senior Data Scientist I"},
            ROW | {"external_id": "004", "salary_min": None},
        ], ""

    def run() -> int:
        return ingest(
            engine,
            pages,
            source="test",
            dataset="tiny",
            synthetic=True,
            snapshot="1",
            parameters={},
        )

    with pytest.raises(TimeoutError):
        run()
    assert not report(engine, "tiny", True)["complete"]
    assert run() == run()
    assert calls == ["", "second", "second"]
    r = report(engine, "tiny", True)
    assert r["complete"] and r["duplicates"] == 3 and r["missing_salary_rate"] == 0.5
    assert r["statuses"] == {
        "accepted": 2,
        "duplicate_id": 1,
        "duplicate_exact": 1,
        "duplicate_near": 1,
    }
    with engine.connect() as c:
        assert list(
            c.scalars(
                select(records.c.duplicate_of).where(
                    records.c.duplicate_of.is_not(None)
                )
            )
        ) == [1, 1, 1]
    with pytest.raises(ValueError, match="origin"):
        report(engine, "tiny", False)


def test_origin_and_rollback(engine: Engine) -> None:
    with pytest.raises(ValueError, match="origin"):
        ingest(
            engine,
            lambda _: ([ROW, ROW | {"is_synthetic": False}], ""),
            source="test",
            dataset="tiny",
            synthetic=True,
            snapshot="1",
            parameters={},
        )
    assert report(engine, "tiny", True)["total_collected"] == 0


def test_adapters(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ADZUNA_APP_KEY", raising=False)
    with pytest.raises(ValueError, match="credentials"):
        adzuna(lambda _: b"", "test")
    for k in ["ADZUNA_APP_ID", "ADZUNA_APP_KEY", "ADZUNA_RETENTION_APPROVED"]:
        monkeypatch.setenv(k, "yes")

    def search(url: str) -> bytes:
        assert "/jobs/us/search/1?" in url
        return json.dumps(
            {
                "count": 51,
                "results": [
                    {"salary_is_predicted": 1, "location": {"area": ["US", "Texas"]}}
                ],
            }
        ).encode()

    rows, page = adzuna(search, "test")("")
    assert rows[0]["salary_source"] == "estimate" and page == "2"

    def federal(url: str) -> bytes:
        assert "continuationtoken=a%2Bb" in url
        return json.dumps(
            {
                "paging": {"next": "/api/historicjoa?continuationtoken=next%3D"},
                "data": [
                    {
                        "positionlocations": [{"positionLocationState": "Ohio"}],
                        "minimumSalary": 0,
                    }
                ],
            }
        ).encode()

    rows, page = historic(federal, "2024-01-01", "2024-01-02", "1560")("a+b")
    assert (
        rows[0]["state"] == "Ohio" and rows[0]["salary_min"] is None and page == "next="
    )


def test_retry() -> None:
    headers = Message()
    headers["Retry-After"] = "3"
    with (
        patch("skillpulse.ingestion.sources.time.sleep") as sleep,
        patch(
            "skillpulse.ingestion.sources.urlopen",
            side_effect=[
                HTTPError("https://example.org", 429, "busy", headers, None),
                io.BytesIO(b"ok"),
            ],
        ) as fetch,
    ):
        assert Client()("https://example.org") == b"ok"
        assert fetch.call_count == 2
        sleep.assert_any_call(3)
    with (
        patch("skillpulse.ingestion.sources.time.sleep"),
        patch(
            "skillpulse.ingestion.sources.urlopen", side_effect=TimeoutError
        ) as fetch,
        pytest.raises(RuntimeError, match="retry"),
    ):
        Client()("https://example.org")
    assert fetch.call_count == 3


def test_reference_adapters() -> None:
    assert (
        onet(b"O*NET-SOC Code,Title\n15-2051.00,Sample\n", "fixture")[0]["payload"][
            "soc"
        ]
        == "15-2051"
    )
    series = {
        "seriesID": CPI,
        "data": [
            {"year": "2024", "period": "M01", "value": "-"},
            {"year": "2024", "period": "M02", "value": "300.4"},
        ],
    }
    rows = cpi(
        lambda _: json.dumps(
            {"status": "REQUEST_SUCCEEDED", "Results": {"series": [series]}}
        ).encode()
    )
    assert [r["payload"]["index"] for r in rows] == [None, "300.4"]
    buf = io.BytesIO()
    pl.DataFrame(
        {
            "AREA": [99, 99],
            "AREA_TITLE": ["U.S."] * 2,
            "O_GROUP": ["detailed"] * 2,
            "OCC_CODE": ["15-2051", "15-1221"],
            "OCC_TITLE": ["Sample", "Other"],
            "A_MEDIAN": ["100000", "*"],
        }
    ).write_excel(buf)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("national.xlsx", buf.getvalue())
    assert [
        r["payload"]["median_annual_usd"] for r in oews(archive.getvalue(), "test")
    ] == ["100000", None]
