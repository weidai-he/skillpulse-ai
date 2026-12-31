"""Explicit target selection and trusted local artifact admission."""

import io
import os
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from skillpulse.db.schema import STATES

router = APIRouter(prefix="/predictions", tags=["predictions"])


class Posting(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    target: Literal["base", "proxy"] = "base"
    occupation: str = Field(min_length=1, max_length=64)
    state: str = Field(pattern="^[A-Z]{2}$")
    quarter: int = Field(ge=1, le=4)
    seniority: str = Field(default="Unknown", max_length=24)
    arrangement: Literal["Unknown", "remote", "hybrid", "onsite"] = "Unknown"
    experience: Literal[
        "Unknown", "Under 2 years", "2 to under 5 years", "5 years or more"
    ] = "Unknown"
    degree: bool
    skills: list[str] = Field(max_length=12)


@lru_cache(maxsize=2)
def artifact(path: str, digest: str) -> dict[str, Any]:
    import joblib

    payload = Path(path).read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise HTTPException(503, "Unreviewed model artifact")
    bundle: dict[str, Any] = joblib.load(io.BytesIO(payload))
    return bundle


@router.post("/salary")
def predict(post: Posting) -> dict[str, Any]:
    if post.state not in STATES:
        raise HTTPException(422, "Unsupported U.S. geography")
    prefix = f"SKILLPULSE_{post.target.upper()}_MODEL"
    path = os.getenv(prefix)
    digest = os.getenv(prefix + "_SHA256")
    if not path or not digest:
        raise HTTPException(503, f"No reviewed {post.target} salary model configured")
    try:
        import pandas as pd

        from skillpulse.ml.data import SKILLS, features, supported
        from skillpulse.ml.explain import explain

        bundle = artifact(path, digest)
    except (ImportError, OSError) as exc:
        raise HTTPException(503, "ML dependencies or model unavailable") from exc
    if (
        bundle["target"] != post.target
        or bundle["meta"]["is_synthetic"]
        or "validated_interval" not in bundle
    ):
        raise HTTPException(503, "Incompatible model")
    if post.target == "base" and not bundle["beats_baselines"]:
        raise HTTPException(503, "Base model failed baseline comparison")
    if set(post.skills) - set(SKILLS) or len(set(post.skills)) != len(post.skills):
        raise HTTPException(422, "Unknown or repeated skills")
    row = features(
        post.occupation,
        post.state,
        post.seniority,
        post.arrangement,
        post.experience,
        post.quarter,
        post.degree,
        set(post.skills),
    )
    if not supported(bundle, row):
        raise HTTPException(422, "Insufficient training support for this input")
    x = pd.DataFrame([row])
    value = float(bundle["models"][bundle["selected"]].predict(x)[0])
    if not 0 < value < float("inf"):
        raise HTTPException(422, "Unreliable extrapolation")
    attrs = explain(bundle, x)
    effects = sorted(
        zip(attrs.feature_names, attrs.values[0].tolist(), strict=True),
        key=lambda p: -abs(p[1]),
    )
    q = bundle["radius"] if bundle["validated_interval"] else None
    limits = [
        "Historical advertised range midpoint only. No actual compensation or causal interpretation.",
        "Restricted to observed training categories. Unusual combinations and future periods may be unreliable.",
    ]
    if post.target == "proxy":
        limits.append(
            "Research only. Compensation basis unknown. This is not a base-pay estimate."
        )
    if not bundle["beats_baselines"]:
        limits.append("Did not outperform both median baselines.")
    if q is None:
        limits.append("Prediction interval withheld due to insufficient validation.")
    return {
        "target": post.target,
        "predicted_advertised_salary_usd": round(value, 2),
        "interval_90_usd": [max(0, round(value - q, 2)), round(value + q, 2)]
        if q is not None
        else None,
        "model_version": digest,
        "model": bundle["selected"],
        "dataset": bundle["meta"]["dataset"],
        "training_snapshot": bundle["meta"].get("snapshot"),
        "fit_count": sum(bundle["counts"][:2]) if "counts" in bundle else None,
        "limitations": limits,
        "shap_reference_usd": float(attrs.base_values[0]),
        "contributions_usd": dict(effects[:5]),
        "remaining_contribution_usd": sum(v for _, v in effects[5:]),
    }
