"""Serve only the reviewed aggregate snapshot. No model fitting on requests."""

import json
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/statistics", tags=["statistics"])
RELEASE = Path(__file__).parents[1] / "statistics" / "results.json"
DIGEST = "f940eb939f459aaf5a5221098ca12147f95637a28f4faf9e642964a7ceebff75"


def snapshot() -> dict[str, Any]:
    try:
        payload = RELEASE.read_text(encoding="utf8")
    except OSError as exc:
        raise HTTPException(503, "Study unavailable") from exc
    if sha256(payload.encode()).hexdigest() != DIGEST:
        raise HTTPException(503, "Unreviewed study release")
    result: dict[str, Any] = json.loads(payload)
    return result


def context(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "meta": data["meta"],
        "scope": "USAJOBS series 1560, 2024–2025. Exploratory associations only. No national, causal or skill inflation inference.",
        "currency": "USD",
        "release": DIGEST,
    }


@router.get("")
def manifest() -> dict[str, Any]:
    data = snapshot()
    return {
        **context(data),
        "intake": data["intake"],
        "sections": ["salary", "disclosure", "skills", "cpi"],
    }


@router.get("/{section}")
def study(section: Literal["salary", "disclosure", "skills", "cpi"]) -> dict[str, Any]:
    data = snapshot()
    return {**context(data), "section": section, "result": data[section]}
