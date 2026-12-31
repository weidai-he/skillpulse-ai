"""Fixed candidates. Final test labels never enter selection or calibration."""

import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import ElasticNet, LinearRegression, Ridge
from sklearn.metrics import (
    mean_absolute_error,
    median_absolute_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost.sklearn import XGBRegressor

from skillpulse.ml.data import CATS, FEATURES, Row, split

SEED = 1560
CUTS = ["2024-07-01", "2024-10-01", "2025-01-01"]


class LocalMedian(RegressorMixin, BaseEstimator):  # type: ignore[misc]
    def fit(self, X: pd.DataFrame, y: Any) -> "LocalMedian":
        df = X.assign(target=np.asarray(y))
        self.groups_ = df.groupby(["occupation", "state"]).target.median().to_dict()
        self.roles = df.groupby("occupation").target.median().to_dict()
        self.global_value = float(np.median(y))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.array(
            [
                self.groups_.get((r, s), self.roles.get(r, self.global_value))
                for r, s in zip(X.occupation, X.state, strict=True)
            ]
        )


def candidates() -> dict[str, Pipeline]:
    regressors = {
        "global": DummyRegressor(strategy="median"),
        "local": LocalMedian(),
        "linear": LinearRegression(),
        "ridge": Ridge(alpha=10),
        "elastic": ElasticNet(alpha=500, l1_ratio=0.95, max_iter=10000),
        "forest": RandomForestRegressor(
            n_estimators=200, min_samples_leaf=5, random_state=SEED, n_jobs=1
        ),
        "xgb": XGBRegressor(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.04,
            min_child_weight=5,
            random_state=SEED,
            n_jobs=1,
        ),
    }
    result = {}
    for name, model in regressors.items():
        pre = ColumnTransformer(
            [
                (
                    "categories",
                    OneHotEncoder(
                        handle_unknown="infrequent_if_exist",
                        min_frequency=5,
                        sparse_output=False,
                        drop="first",
                    ),
                    CATS,
                ),
                ("binary", StandardScaler(), FEATURES[len(CATS) :]),
            ],
            verbose_feature_names_out=False,
        )
        result[name] = Pipeline(
            [
                ("encode", "passthrough" if name in ("global", "local") else pre),
                ("model", model),
            ]
        )
    return result


def metrics(y: Any, pred: Any) -> Row:
    return {
        "n": len(y),
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(root_mean_squared_error(y, pred)),
        "median_ae": float(median_absolute_error(y, pred)),
        "r2": float(r2_score(y, pred)) if len(y) > 1 and np.std(y) > 0 else None,
    }


def radius(errors: np.ndarray) -> float | None:
    n = len(errors)
    if n < 30:
        return None
    return float(np.sort(np.abs(errors))[math.ceil(0.9 * (n + 1)) - 1])


def train(df: pd.DataFrame) -> Row:
    train, valid, cal, test = split(df, CUTS)
    if any(
        len(g) < m
        for g, m in zip([train, valid, cal, test], [80, 20, 10, 20], strict=True)
    ):
        raise ValueError("Insufficient independent temporal partitions")
    folds = []
    for boundary in ("2024-03-01", "2024-05-01"):
        a, b = split(train, [boundary])
        b = b[b.posted < ("2024-05-01" if boundary == "2024-03-01" else CUTS[0])]
        if min(len(a), len(b)) < 10:
            raise ValueError("Insufficient rolling validation")
        folds.append((a, b))
    scores: Row = {}
    models = candidates()
    for name, pipe in models.items():
        cv = []
        for a, b in folds:
            pipe.fit(a[FEATURES], a.y)
            cv.append(metrics(b.y, pipe.predict(b[FEATURES]))["mae"])
        pipe.fit(train[FEATURES], train.y)
        scores[name] = {
            "cv_mae": cv,
            "validation": metrics(valid.y, pipe.predict(valid[FEATURES])),
        }
    best = min(list(models)[2:], key=lambda k: scores[k]["validation"]["mae"])
    fit = pd.concat([train, valid])
    for pipeline in models.values():
        pipeline.fit(fit[FEATURES], fit.y)
    q = radius(cal.y.to_numpy() - models[best].predict(cal[FEATURES]))
    return {
        "models": models,
        "selected": best,
        "scores": scores,
        "radius": q,
        "counts": [len(x) for x in (train, valid, cal, test)],
        "support": {k: fit[k].value_counts().to_dict() for k in FEATURES},
        "pairs": fit.groupby(["occupation", "state"]).size().to_dict(),
    }


def evaluate(bundle: Row, df: pd.DataFrame) -> Row:
    test = split(df, CUTS)[-1]
    results: Row = {}
    for name, pipe in bundle["models"].items():
        pred = pipe.predict(test[FEATURES])
        results[name] = metrics(test.y, pred)
        scored = test.assign(pred=pred)
        results[name]["groups"] = {
            key: {
                label: metrics(g.y, g.pred)
                if len(g) >= 5
                else {"n": len(g), "suppressed": True}
                for label, g in scored.groupby(key)
            }
            for key in ["occupation", "seniority", "region"]
        }
    for score in results.values():
        score["mae_savings"] = {
            key: results[key]["mae"] - score["mae"] for key in ("global", "local")
        }
    best = bundle["selected"]
    q = bundle["radius"]
    interval = None
    if q is not None:
        residual = np.abs(test.y - bundle["models"][best].predict(test[FEATURES]))
        hits = int((residual <= q).sum())
        interval = {
            "hits": hits,
            "n": len(test),
            "coverage": hits / len(test),
            "width": 2 * q,
            "validated": len(test) >= 50 and hits / len(test) >= 0.85,
        }
    return {"test": results, "interval": interval}
