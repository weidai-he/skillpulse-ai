"""Common selection and provenance for all descriptive analytics routes."""

import json
import os
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from skillpulse.analytics import metrics, workspace
from skillpulse.analytics.cohort import UNKNOWN, Job, Mode, Row, cohort, filtered
from skillpulse.db.schema import STATES
from skillpulse.db.seed import ROLES
from skillpulse.ingestion.private import FED, published

router = APIRouter(prefix="/analytics", tags=["Posting analytics"])


def selection(
    request: Request,
    mode: Mode = "research",
    dataset: Annotated[
        str, Query(pattern=r"^[A-Za-z0-9_.-]{1,100}$")
    ] = "federal-jan24",
    occupation: str | None = None,
    metro: str | None = None,
    experience: str | None = None,
    source: str | None = None,
    release: Annotated[
        str | None,
        Query(
            pattern=r"^(?:federal-1560-2024-25|(?:combined|private)-v1-\d{4}-\d{2}-\d{2})$"
        ),
    ] = None,
    sector: str | None = None,
    industry: str | None = None,
    employer: str | None = None,
    provenance: str | None = None,
    collected: date | None = None,
    state: str | None = None,
    seniority: Literal[
        "entry level",
        "intern",
        "junior",
        "mid level",
        "senior",
        "lead",
        "principal",
        "staff",
        "Unknown",
    ]
    | None = None,
    start: date | None = None,
    end: date | None = None,
    arrangement: Literal["onsite", "remote", "hybrid", "Unknown"] | None = None,
) -> tuple[Row, list[Job]]:
    if (
        (start and end and start > end)
        or (state is not None and state not in [*STATES, UNKNOWN])
        or (occupation is not None and occupation not in ROLES)
    ):
        raise HTTPException(422, "Unsupported filters")
    try:
        demo_engine = getattr(request.app.state, "demo_engine", None)
        engine = (
            demo_engine
            if mode == "demo" and demo_engine is not None
            else request.app.state.engine
        )
        rows, meta = cohort(engine, mode, release or dataset)
        versions = (
            []
            if mode == "demo"
            else [v for v in published(engine) if v.startswith("private-v1-")]
        )
    except LookupError as exc:
        raise HTTPException(404, "No eligible research dataset") from exc
    except ValueError as exc:
        raise HTTPException(409, "Dataset not ready") from exc
    subset = filtered(rows, occupation, state, seniority, start, end, arrangement)
    subset = [
        r
        for r in subset
        if (not metro or r.metro == metro)
        and (not sector or r.sector == sector)
        and (not industry or r.industry == industry)
        and (not employer or r.employer == employer)
        and (not provenance or r.provenance == provenance)
        and (not collected or r.collected == collected.isoformat())
        and (not source or r.source == source)
        and (not experience or r.experience_band == experience)
    ]
    return {
        **meta,
        "options": {
            "release": [
                FED,
                *versions,
                *[v.replace("private-", "combined-", 1) for v in versions],
            ]
            if versions
            else [],
            **{
                field: sorted({getattr(r, field) for r in rows})
                for field in [
                    "source",
                    "sector",
                    "industry",
                    "provenance",
                    "collected",
                    "metro",
                    "seniority",
                    "arrangement",
                    "experience_band",
                ]
            },
        },
        "postings": len(subset),
        "filters": {
            "sector": sector,
            "industry": industry,
            "employer": employer,
            "provenance": provenance,
            "collected": collected,
            "occupation": occupation,
            "metro": metro,
            "experience": experience,
            "source": source,
            "state": state,
            "seniority": seniority,
            "start": start,
            "end": end,
            "arrangement": arrangement,
        },
    }, subset


Sample = Annotated[tuple[Row, list[Job]], Depends(selection)]


@router.get("/workspace")
def dashboard(
    sample: Sample,
    section: Literal[
        "overview", "geography", "skills", "salaries", "roles", "jobs"
    ] = "overview",
) -> Row:
    meta, rows = sample
    public = {"usajobs", "synthetic generator", "stapply:greenhouse", "stapply:lever"}
    if all(j.source in public for j in rows):
        meta["options"]["employer"] = sorted({j.employer for j in rows if j.employer})
    if section == "jobs" and any(j.source not in public for j in rows):
        raise HTTPException(403, "This source does not support public listings")
    return {**meta, "roles": list(ROLES), "data": workspace.charts(rows, section)}


@router.get("/evaluations")
def evaluations() -> Row:
    root = Path("docs")
    try:
        ml = json.loads((root / "phase6-evaluation.json").read_text(encoding="utf8"))
        audit = json.loads((root / "research-audit.json").read_text(encoding="utf8"))
        rag = json.loads((root / "retrieval-postgres.json").read_text(encoding="utf8"))
        ai = json.loads((root / "career-evaluation.json").read_text(encoding="utf8"))
        nlp = (
            (root / "nlp-evaluation.md")
            .read_text(encoding="utf8")
            .split("Federal text manifest")[0]
        )
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Evaluation reports unavailable") from exc
    return {
        "dataset": FED,
        "audit": audit,
        "ml": ml,
        "rag": rag,
        "ai": ai,
        "nlp": nlp,
        "configured": bool(
            os.getenv("SKILLPULSE_PROXY_MODEL")
            and os.getenv("SKILLPULSE_PROXY_MODEL_SHA256")
        ),
    }


@router.get("/overview")
def overview(sample: Sample) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.overview(rows)}


@router.get("/skills")
def skills(sample: Sample) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.skills(rows)}


@router.get("/salaries")
def salaries(sample: Sample) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.salaries(rows)}


@router.get("/co-occurrence")
def relationships(sample: Sample, min_count: Annotated[int, Query(ge=1)] = 2) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.associations(rows, min_count)}


@router.get("/requirements")
def requirements(sample: Sample) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.requirements(rows)}


def comparison(sample: Sample, field: str) -> Row:
    meta, rows = sample
    return {**meta, "data": metrics.groups(rows, field)}


@router.get("/occupations")
def occupations(sample: Sample) -> Row:
    return comparison(sample, "role")


@router.get("/states")
def states(sample: Sample) -> Row:
    return comparison(sample, "state")


@router.get("/metros")
def metros(sample: Sample) -> Row:
    return comparison(sample, "metro")


@router.get("/arrangements")
def arrangements(sample: Sample) -> Row:
    return comparison(sample, "arrangement")


@router.get("/seniority")
def seniority(sample: Sample) -> Row:
    return comparison(sample, "seniority")


@router.get("/sources")
def sources(sample: Sample) -> Row:
    return comparison(sample, "source")


@router.get("/experience")
def experience(sample: Sample) -> Row:
    return comparison(sample, "experience_band")
