"""Synthetic isolation and denominator checks. No live data or weights required."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine

from skillpulse.analytics.cohort import VERSION, Job, filtered, unique
from skillpulse.analytics.metrics import (
    associations,
    overview,
    requirements,
    salaries,
    sensitivity,
    skills,
)
from skillpulse.api.main import create_app
from skillpulse.db.seed import seed
from skillpulse.ingestion.pipeline import ingest
from skillpulse.ingestion.store import batches
from skillpulse.nlp.store import documents, mentions, metadata, runs

BASE = "/api/v1/analytics/"
ROUTES = [
    "overview",
    "skills",
    "occupations",
    "states",
    "metros",
    "salaries",
    "co-occurrence",
    "requirements",
    "seniority",
    "arrangements",
    "sources",
    "experience",
]


def posting(key: str) -> Job:
    return Job(
        key,
        "Data Scientist",
        "CA",
        date(2024, 1, 1),
        "unit",
        extracted=True,
        text="Example",
    )


def test_sensitivity_and_unobserved_requirements() -> None:
    rows = [posting(str(i)) for i in range(6)]
    for i, job in enumerate(rows):
        job.text = "Mathematics, statistics, computer science"
        job.employer = str(i)
        job.low = job.high = float(100000 + i)
    rows[0].text += ". Applied statistics."
    result = sensitivity(rows)
    assert result["degree_list"]["count"] == 6
    assert result["statistics_outside_list"]["count"] == 1
    assert result["leave_employer_out_median_range"] == [100002, 100003]
    rows[0].text = ""
    assert requirements(rows)["analyzed"] == 5
    assert sensitivity(rows[:5])["leave_employer_out_median_range"] is None


def test_denominators_and_lift() -> None:
    a, b, c, d, e = [posting(k) for k in "abcde"]
    a.skills = {"Python": {"required", "preferred"}, "SQL": {"unspecified"}}
    b.skills = {"Python": {"required"}}
    c.skills = {"SQL": {"preferred"}}
    e.extracted = False
    rows = [a, b, c, d, e]
    top = skills(rows)[0]
    assert (
        top["count"] == 2 and top["denominator"] == 4 and top["required"]["count"] == 2
    )
    assert top["preferred"]["percent"] == 25
    result = associations(rows, 1)
    assert result["counts"] == [[2, 1], [1, 2]]
    assert result["jaccard"][0][1] == pytest.approx(1 / 3)
    assert result["rules"][0]["support"]["percent"] == 25
    assert result["rules"][0]["confidence"]["percent"] == 50
    assert result["rules"][0]["lift"] == 1
    assert associations(rows)["edges"] == []
    assert overview([])["missing"]["metro"]["percent"] is None
    assert requirements(rows)["education"][0]["count"] == 4


def test_salary_and_overlap() -> None:
    rows = [posting(str(i)) for i in range(6)]
    for j in rows:
        j.low, j.high = 50000, 70000
        j.employer = "Sample"
        j.text = " ".join(map(str, range(90)))
    rows[0].high = None
    assert salaries(rows)["median_midpoint"] == 60000
    assert salaries(rows)["coverage"]["count"] == 5
    assert salaries(rows[:-1])["suppressed"]
    rows[2].text += " revised"
    rows[-1].posted = date(2024, 2, 1)
    assert len(unique(rows)) == 3
    assert filtered(rows, start=date(2024, 2, 1), end=date(2024, 2, 1)) == rows[-1:]


@pytest.fixture
def database(tmp_path: Path) -> Iterator[Engine]:
    engine = create_engine(f"sqlite:///{tmp_path / 'test.sqlite'}")
    metadata.create_all(engine)

    def page(cursor: str) -> tuple[list[dict[str, object]], str]:
        return [
            {
                "title": "Senior Data Scientist",
                "external_id": str(i),
                "company": f"Test {i}",
                "posted_on": "2024-01-01",
                "country": "US",
                "state": "CA",
                "mode": "hybrid",
                "salary_source": "employer" if i < 5 else "estimate",
                "currency": "USD",
                "period": "annual",
                "salary_min": 50000,
                "salary_max": 70000,
                "county_fips": "06075",
                "experience_years": 3,
            }
            for i in range(6)
        ], ""

    for synthetic in (False, True):
        ingest(
            engine,
            page,
            source="usajobs",
            dataset="federal-jan24",
            synthetic=synthetic,
            snapshot="fake",
            parameters={},
            metros={"06075": ("41860", "Test metro")},
        )
    with engine.begin() as c:
        for i in range(1, 13):
            c.execute(
                documents.insert().values(observation_id=i, body="SQL", digest=str(i))
            )
            for version in [VERSION, "old"]:
                run = c.execute(
                    runs.insert()
                    .values(
                        document_id=i,
                        method="rules",
                        version=version,
                        status="complete",
                        usage={},
                        elapsed_ms=1,
                    )
                    .returning(runs.c.id)
                ).scalar_one()
                c.execute(
                    mentions.insert().values(
                        run_id=run,
                        kind="skill",
                        value="SQL" if version == VERSION and i <= 6 else "Leak",
                        priority="required",
                        start=0,
                        end=3,
                        quote="SQL",
                    )
                )
    yield engine
    engine.dispose()


def test_all_endpoints(database: Engine) -> None:
    params = {
        "occupation": "Data Scientist",
        "state": "CA",
        "start": "2024-01-01",
        "end": "2024-01-01",
        "arrangement": "hybrid",
        "seniority": "senior",
    }
    with TestClient(create_app(database)) as client:
        assert {BASE + path for path in ROUTES} <= set(
            client.get("/openapi.json").json()["paths"]
        )
        snapshots = set()
        for route in ROUTES:
            result = client.get(BASE + route, params=params)
            assert result.status_code == 200, result.text
            record = result.json()
            assert record["postings"] == 6 and not record["is_synthetic"]
            assert "Leak" not in result.text and "Test 0" not in result.text
            snapshots.add(record["snapshot"])
            assert (
                client.get(BASE + route, params={"state": "WA"}).json()["postings"] == 0
            )
        assert len(snapshots) == 1
        dashboard = client.get(
            BASE + "workspace",
            params={
                **params,
                "metro": "41860",
                "experience": "2 to under 5 years",
                "source": "usajobs",
                "section": "skills",
            },
        ).json()
        assert dashboard["postings"] == 6
        assert dashboard["data"]["salary"]["median_midpoint"] == 60000
        assert dashboard["data"]["matrix"]["counts"] == [[6]]
        for k in ["metro", "experience", "source"]:
            assert (
                client.get(BASE + "workspace", params={k: "unobserved"}).json()[
                    "postings"
                ]
                == 0
            )
        for field, value in [
            ("state", "OR"),
            ("occupation", "AI Engineer"),
            ("seniority", "lead"),
            ("arrangement", "remote"),
            ("start", "2024-02-01"),
            ("end", "2023-12-31"),
        ]:
            assert (
                client.get(BASE + "overview", params={field: value}).json()["postings"]
                == 0
            )
        assert client.get(BASE + "metros").json()["data"][0]["label"] == "41860"
        assert (
            client.get(BASE + "experience").json()["data"][0]["label"]
            == "2 to under 5 years"
        )
        assert client.get(BASE + "salaries").json()["data"]["coverage"]["count"] == 5
        assert client.get(BASE + "skills").json()["data"][0]["count"] == 6
        assert client.get(BASE + "overview?state=PR").status_code == 422
        assert (
            client.get(BASE + "skills?start=2024-01-02&end=2024-01-01").status_code
            == 422
        )
        assert client.get(BASE + "overview?mode=invalid").status_code == 422
        assert client.get(BASE + "overview?dataset=missing").status_code == 404
        with database.begin() as c:
            c.execute(batches.update().values(status="partial"))
        assert client.get(BASE + "overview").status_code == 409


def test_demo_is_explicit(database: Engine) -> None:
    with database.begin() as c:
        c.execute(
            batches.update()
            .values(synthetic=True, snapshot="synthetic")
            .where(batches.c.synthetic.is_(False))
        )
        seed(c)
    with TestClient(create_app(database)) as client:
        assert client.get(BASE + "overview").status_code == 404
        response = client.get(BASE + "overview?mode=demo&arrangement=remote").json()
        assert response["is_synthetic"] and response["postings"] == 1082
        assert response["dataset"] == "synthetic-us-v1"
        req = client.get(BASE + "requirements?mode=demo").json()["data"]
        assert req["analyzed"] == 0 and req["education"] == []
