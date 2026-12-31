"""Read-only, explicitly scoped requirement results."""

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.sql import Select

from skillpulse.ingestion.store import batches, records
from skillpulse.nlp.store import documents, mentions, runs

router = APIRouter(prefix="/requirements", tags=["Synthetic job requirements"])
type Method = Literal["rules", "transformer", "llm"]


def scope(dataset: str, method: Method, version: str) -> Select[Any]:
    return (
        select(
            runs.c.id.label("run_id"),
            records.c.id.label("observation_id"),
            records.c.role,
            records.c.external_id,
            documents.c.digest,
            runs.c.method,
            runs.c.version,
        )
        .select_from(runs.join(documents).join(records).join(batches))
        .where(
            batches.c.synthetic.is_(True),
            batches.c.dataset == dataset,
            batches.c.status == "complete",
            records.c.status == "accepted",
            records.c.verified.is_(True),
            runs.c.status == "complete",
            runs.c.method == method,
            runs.c.version == version,
        )
    )


@router.get("/skills")
def skills(
    request: Request, dataset: str, version: str, method: Method = "rules"
) -> dict[str, Any]:
    base = scope(dataset, method, version).subquery()
    count = func.count(func.distinct(base.c.observation_id))
    query = (
        select(mentions.c.value, mentions.c.category, count.label("postings"))
        .select_from(base.join(mentions, mentions.c.run_id == base.c.run_id))
        .where(mentions.c.kind == "skill")
        .group_by(mentions.c.value, mentions.c.category)
        .order_by(count.desc(), mentions.c.value)
    )
    with request.app.state.engine.connect() as c:
        return {
            "dataset": dataset,
            "is_synthetic": True,
            "method": method,
            "version": version,
            "documents": c.scalar(select(func.count()).select_from(base)),
            "skills": [dict(r) for r in c.execute(query).mappings()],
        }


@router.get("/jobs/{observation_id}")
def requirements(
    request: Request,
    observation_id: int,
    dataset: str,
    version: str,
    method: Method = "rules",
) -> dict[str, Any]:
    with request.app.state.engine.connect() as c:
        row = (
            c.execute(
                scope(dataset, method, version).where(records.c.id == observation_id)
            )
            .mappings()
            .first()
        )
        if row is None:
            raise HTTPException(404, "No released extraction")
        items = c.execute(
            select(mentions)
            .where(mentions.c.run_id == row["run_id"])
            .order_by(mentions.c.start)
        ).mappings()
        return {
            "dataset": dataset,
            "is_synthetic": True,
            **row,
            "requirements": [dict(item) for item in items],
        }
