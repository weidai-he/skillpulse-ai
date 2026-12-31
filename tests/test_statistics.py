"""Release guardrails and isolated computational checks."""

import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from skillpulse.api import statistics
from skillpulse.api.main import create_app


def test_release(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(create_app(create_engine("sqlite://"))) as client:
        root = "/api/v1/statistics"
        release = client.get(root).json()
        assert release["meta"]["is_synthetic"] is False
        assert release["meta"]["mode"] == "research"
        assert len(release["meta"]["batches"]) == 8
        for section in release["sections"]:
            assert (
                client.get(root + "/" + section).json()["release"] == release["release"]
            )
        assert client.get(root + "/before_overlap").status_code == 422
        disclosure = client.get(root + "/disclosure").json()["result"]
        assert disclosure["unusable_periods"] == {"Without Compensation": 2}
        model = client.get(root + "/salary").json()["result"]
        assert model["n"] == 371
        assert len(model["estimates"]) == 8
        for row in model["estimates"]:
            assert row["with"] + row["without"] == model["n"]
            assert row["association_pct"] == pytest.approx(
                100 * math.expm1(row["beta"])
            )
            assert row["p"] <= row["bh_q"] <= 1
            assert row["ci95_pct"][0] < row["association_pct"] < row["ci95_pct"][1]
        path = tmp_path / "edited.json"
        path.write_text("{}")
        monkeypatch.setattr(statistics, "RELEASE", path)
        assert client.get(root).status_code == 503


def test_cpi() -> None:
    pytest.importorskip("statsmodels")
    import pandas as pd

    from skillpulse.statistics.study import BASE, real_pay

    df = pd.DataFrame(
        {
            "mid": [200] * 21,
            "year": [2025] * 21,
            "month": ["2025-01"] * 20 + ["2025-02"],
        }
    )
    result = real_pay(df, {BASE: 100, "2025-01": 125})
    assert result["excluded"] == {"2025-02": 1}
    assert result["annual"][0]["real_median"] == 160
    with pytest.raises(ValueError):
        real_pay(df, {})


def test_gates() -> None:
    pytest.importorskip("statsmodels")
    from datetime import date

    from skillpulse.analytics.cohort import Job
    from skillpulse.statistics.models import fit
    from skillpulse.statistics.study import frame, trends

    df = frame(
        [
            Job(
                str(i),
                "Data Scientist",
                "MD",
                date(2024, 1, 1),
                "fixture",
                employer=str(i % 11),
                extracted=True,
            )
            for i in range(200)
        ]
    )
    df["Python"] = df["SQL"] = [0, 1] * 100
    assert fit(df.iloc[:120], ["SQL"])["status"] == "suppressed"
    assert fit(df, ["SQL", "Python"])["reason"] == "Rank deficient"
    assert fit(df, ["Spark"])["estimates"] == []
    assert trends(df)["standardized_difference"] is None
