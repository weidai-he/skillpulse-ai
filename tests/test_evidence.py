"""Check published research claims even in a clone without private data."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from skillpulse.api.main import app


def test_research_releases() -> None:
    with TestClient(app) as client:
        scores = client.get("/api/v1/analytics/evaluations").json()
        study = client.get("/api/v1/statistics/salary").json()["result"]
    audit = scores["audit"]
    f, p, c = audit["cohorts"]
    assert (f["n"], p["n"], c["n"]) == (376, 460, 836)
    assert (
        f["hash"]
        == scores["ml"]["meta"]["snapshot"]
        == scores["ai"]["snapshot"]
        == scores["rag"]["context"]["snapshot"]
    )
    for sample in (f, p, c):
        for key in ("source", "role", "industry", "state", "sector", "provenance"):
            assert sum(sample[key].values()) == sample["n"]
    report = json.loads(Path("docs/private-v1-2026-12-30.json").read_text())
    assert report["unique"] == p["n"]
    assert report["salary"] == audit["salary"]
    assert p["coverage"]["Single usable annualized range"] == 109
    federal = audit["federal"]
    assert study["n"] == federal["regression_n"] == 371
    assert len(study["estimates"]) == federal["tests"] == 8
    assert (
        sum(x["bh_q"] <= 0.05 for x in study["estimates"])
        == federal["discoveries"]
        == 0
    )
    assert federal["models"] == len(scores["ml"]["test"]) == 7
    assert federal["test_n"] == 27
    assert federal["xgb_mae"] == round(scores["ml"]["test"]["xgb"]["mae"]) == 24179
    assert (
        federal["median_mae"] == round(scores["ml"]["test"]["global"]["mae"]) == 25261
    )
    assert (
        federal["ndcg5"]
        == round(scores["rag"]["summary"]["hybrid"]["ndcg"], 3)
        == 0.839
    )
    assert (
        federal["passed"] == sum(case["passed"] for case in scores["ai"]["cases"]) == 15
    )
