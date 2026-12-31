"""Isolated contract checks. Generated test rows never enter research runs."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from skillpulse.api import prediction
from skillpulse.api.main import create_app

PATH = "/api/v1/predictions/salary"
POST = {
    "occupation": "Data Scientist",
    "state": "DC",
    "quarter": 1,
    "degree": True,
    "skills": ["SQL"],
}


def test_no_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SKILLPULSE_BASE_MODEL", raising=False)
    with TestClient(create_app(create_engine("sqlite://"))) as c:
        assert c.post(PATH, json=POST).status_code == 503
        for invalid in (
            {"state": "PR"},
            {"salary": 1},
            {"quarter": 5},
            {"degree": "yes"},
            {"target": "cash"},
        ):
            assert c.post(PATH, json=POST | invalid).status_code == 422


def test_filter_and_group_purge() -> None:
    pd = pytest.importorskip("pandas")
    from skillpulse.ml.data import eligible, safe_text, split

    pay = {
        "unit": "year",
        "currency": "USD",
        "source": "employer",
        "basis": "base",
        "annual_min_usd": "50000",
        "annual_max_usd": "60000",
    }
    assert eligible(pay, "base")
    for bad in (
        {"unit": "month"},
        {"currency": "EUR"},
        {"source": "estimate"},
        {"basis": "total"},
        {"basis": "unknown"},
        {"annual_min_usd": "70000"},
        {"annual_max_usd": None},
    ):
        assert not eligible(pay | bad, "base")
    assert eligible(pay | {"basis": "unknown"}, "proxy")
    assert "Python" not in safe_text("Python pays $55,000. SQL required.")
    df = pd.DataFrame(
        {
            "posted": ["2023", "2024", "2024", "2025", "2025"],
            "links": [[1], [1, 2], [3], [2], [4]],
        }
    )
    assert [list(g.index) for g in split(df, ["2024", "2025"])] == [[0], [2], [4]]


def test_conformal_and_fallback() -> None:
    pytest.importorskip("xgboost")
    import numpy as np
    import pandas as pd

    from skillpulse.ml.models import LocalMedian, radius

    assert radius(np.arange(29)) is None
    assert radius(np.arange(30)) == 27
    frame = pd.DataFrame({"occupation": ["A", "A", "B"], "state": ["DC", "VA", "MD"]})
    model = LocalMedian().fit(frame, [100, 200, 500])
    assert list(
        model.predict(
            pd.DataFrame({"occupation": ["A", "A", "C"], "state": ["VA", "CA", "DC"]})
        )
    ) == [200, 150, 200]


def test_mock_prediction(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("shap")
    pytest.importorskip("xgboost")
    import pandas as pd

    from skillpulse.ml.data import features
    from skillpulse.ml.models import candidates

    rows = [
        features(
            "Data Scientist",
            "DC",
            "Unknown",
            "Unknown",
            "Unknown",
            1,
            True,
            {"SQL"} if i % 2 else set(),
        )
        for i in range(20)
    ]
    x = pd.DataFrame(rows)
    model = candidates()["ridge"].fit(x, [50000, 60000] * 10)
    fixture = {
        "target": "base",
        "selected": "ridge",
        "models": {"ridge": model},
        "background": model["encode"].transform(x),
        "meta": {"dataset": "mock-only", "is_synthetic": False},
        "support": {k: x[k].value_counts().to_dict() for k in x},
        "pairs": {("Data Scientist", "DC"): 20},
        "beats_baselines": True,
        "validated_interval": True,
        "radius": 10000,
    }
    monkeypatch.setenv("SKILLPULSE_BASE_MODEL", "mock")
    monkeypatch.setenv("SKILLPULSE_BASE_MODEL_SHA256", "mock-version")
    monkeypatch.setattr(prediction, "artifact", lambda path, digest: fixture)
    with TestClient(create_app(create_engine("sqlite://"))) as client:
        r = client.post(PATH, json=POST)
        assert r.status_code == 200
        result = r.json()
        assert result["interval_90_usd"][1] - result["interval_90_usd"][
            0
        ] == pytest.approx(20000)
        assert result["predicted_advertised_salary_usd"] == pytest.approx(
            result["shap_reference_usd"]
            + sum(result["contributions_usd"].values())
            + result["remaining_contribution_usd"],
            abs=0.01,
        )
        assert client.post(PATH, json=POST | {"state": "CA"}).status_code == 422
        assert client.post(PATH, json=POST | {"skills": ["unknown"]}).status_code == 422
        fixture["target"] = "proxy"
        assert client.post(PATH, json=POST).status_code == 503
