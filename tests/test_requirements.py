import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select

from skillpulse.api.main import create_app
from skillpulse.nlp.batch import prepare, process
from skillpulse.nlp.engine import Rules
from skillpulse.nlp.evaluation import annotate, evaluate, fixtures, metrics
from skillpulse.nlp.providers import LLM
from skillpulse.nlp.store import metadata, runs


@pytest.fixture(scope="module")
def rules() -> Rules:
    return Rules()


def test_aliases_and_spans(rules: Rules) -> None:
    text = "Required: AWS, Amazon Web Services, Postgres and PostgreSQL. Preferred: sklearn, Scikit-learn, LLMs and Large Language Models."
    found = rules.extract(text)
    assert [m.value for m in found] == ["AWS"] * 2 + ["PostgreSQL"] * 2 + [
        "Scikit-learn"
    ] * 2 + ["Large Language Models"] * 2
    assert [m.priority for m in found] == ["required"] * 4 + ["preferred"] * 4
    assert all(text[m.start : m.end] == m.quote for m in found)


def test_short_skills(rules: Rules) -> None:
    text = (
        "Machine Learning Engineer\nRequired: machine learning. Azure would be a plus."
    )
    assert [
        (m.value, m.priority) for m in rules.extract(text) if m.kind == "skill"
    ] == [("Machine learning", "required"), ("Azure", "preferred")]
    assert not rules.extract(
        "Go to market. Vitamin C. R&D. Sales qualified lead (SQL)."
    )
    assert {
        m.value
        for m in rules.extract("Required programming languages: R, Go, C and SQL.")
    } == {"Go", "C", "R", "SQL"}
    assert not rules.extract("No Java required. Python is not required.")


def test_requirements(rules: Rules) -> None:
    text = "Senior Data Engineer\nMust have 3+ years of experience. Master's degree preferred.\nAWS Certified Solutions Architect.\nBuild data pipelines."
    assert {m.kind for m in rules.extract(text)} == {
        "skill",
        "seniority",
        "experience",
        "education",
        "certification",
        "responsibility",
    }


class Fake:
    model = "fixture"

    def __init__(self, body: str) -> None:
        self.body = body

    def request(self, text: str) -> tuple[str, int, int]:
        return self.body, 100, 10


@pytest.mark.parametrize(
    "raw",
    [
        "oops",
        "{}",
        '{"items":[{"kind":"skill","priority":"required","quote":"Java","start":0}]}',
        '{"items":[{"kind":"skill","priority":"required","quote":"Python","start":4}]}',
    ],
)
def test_bad_responses(raw: str) -> None:
    with pytest.raises(ValueError):
        LLM(Fake(raw)).extract("Python")


def test_structured_cost_and_retry() -> None:
    reply = json.dumps(
        {
            "items": [
                {
                    "kind": "skill",
                    "priority": "preferred",
                    "quote": "Postgres",
                    "start": 0,
                }
            ]
        }
    )
    provider = Fake(reply)
    engine = LLM(provider, (1, 2))
    assert engine.extract("Postgres")[0].value == "PostgreSQL"
    assert engine.cost_usd == pytest.approx(0.00012)
    with (
        patch("skillpulse.nlp.providers.time.sleep"),
        patch.object(provider, "request", side_effect=[TimeoutError, (reply, 100, 10)]),
    ):
        assert engine.extract("Postgres")[0].priority == "preferred"
        assert engine.usage["requests"] == 2 and engine.cost_usd is None


def test_incremental_api_and_annotation(tmp_path: Path, rules: Rules) -> None:
    db = create_engine(f"sqlite:///{tmp_path / 'nlp.sqlite'}")
    metadata.create_all(db)
    fixtures(db, "fixture")
    assert prepare(db, "fixture", True)["new"] == 16
    assert prepare(db, "fixture", True)["new"] == 0
    assert process(db, "fixture", True, rules, limit=2) == {"complete": 2}
    assert process(db, "fixture", True, rules) == {"skipped": 2, "complete": 14}
    assert process(db, "fixture", True, rules) == {"skipped": 16}
    assert process(db, "fixture", True, LLM(Fake("oops")), limit=1) == {"failed": 1}
    with db.connect() as c:
        assert (
            c.scalar(select(runs.c.error).where(runs.c.status == "failed"))
            == "ValidationError"
        )
    result = evaluate(db, "fixture", True)
    assert result["methods"]["rules/" + rules.version]["completed"] == 16
    assert "metrics" not in result["methods"]["llm/v1.2/prompt1/fixture"]
    path = tmp_path / "review.jsonl"
    annotate(db, "fixture", True, path)
    with pytest.raises(ValueError, match="Unverified"):
        evaluate(db, "fixture", True, path)
    params = {"dataset": "fixture", "version": rules.version}
    with TestClient(create_app(db)) as client:
        base = "/api/v1/requirements/"
        assert client.get(base + "skills", params=params).json()["documents"] == 16
        data = client.get(base + "jobs/1", params=params).json()
        assert data["is_synthetic"] and data["requirements"]
        assert (
            client.get(
                base + "jobs/1", params={**params, "dataset": "private"}
            ).status_code
            == 404
        )
    db.dispose()


def test_metrics() -> None:
    assert metrics(Counter(tp=2, fp=1, fn=3))["f1"] == 0.5
    assert metrics(Counter())["precision"] is None
