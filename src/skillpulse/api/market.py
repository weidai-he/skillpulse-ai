from collections import Counter
from statistics import median
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import Engine, Subquery, func, select

from skillpulse.db import schema as s
from skillpulse.db.seed import DATASET

router = APIRouter(prefix="/market", tags=["Synthetic market"])


def demo_database(request: Request) -> Engine:
    db: Engine = request.app.state.demo_engine or request.app.state.engine
    return db


class Origin(BaseModel):
    dataset: str = DATASET
    is_synthetic: Literal[True] = True


class Count(BaseModel):
    label: str
    count: int


class Series(Origin):
    items: list[Count]


class Summary(Origin):
    postings: int
    companies: int
    median_usd: float | None
    remote: int
    monthly: list[Count]


def cohort(
    state: Annotated[str | None, Query(pattern="^[A-Z]{2}$")] = None,
) -> Subquery:
    j = s.jobs.c
    q = (
        select(
            j.id,
            j.posted_on,
            j.company_id,
            j.is_remote,
            s.locations.c.state,
            s.occupations.c.name,
            s.salaries.c.annual_usd,
        )
        .select_from(
            s.jobs.join(s.runs)
            .join(s.datasets)
            .join(s.locations)
            .join(s.occupations)
            .outerjoin(s.salaries)
        )
        .where(
            s.datasets.c.is_synthetic.is_(True),
            s.datasets.c.identifier == DATASET,
            j.geo_verified.is_(True),
        )
    )
    if state:
        if state not in s.STATES:
            raise HTTPException(422, "Unsupported state")
        q = q.where(s.locations.c.state == state)
    return q.subquery()


Population = Annotated[Subquery, Depends(cohort)]


@router.get("/summary")
def summary(request: Request, p: Population) -> Summary:
    with demo_database(request).connect() as c:
        rows = c.execute(select(p)).all()
    months = Counter(r.posted_on.strftime("%Y-%m") for r in rows)
    pay = [r.annual_usd for r in rows if r.annual_usd is not None]
    return Summary(
        postings=len(rows),
        companies=len({r.company_id for r in rows}),
        median_usd=median(pay) if pay else None,
        remote=sum(bool(r.is_remote) for r in rows),
        monthly=[Count(label=m, count=n) for m, n in sorted(months.items())],
    )


def counts(request: Request, p: Subquery, field: str) -> Series:
    key = p.c[field]
    with demo_database(request).connect() as c:
        rows = c.execute(
            select(key, func.count()).group_by(key).order_by(func.count().desc(), key)
        )
        return Series(items=[Count(label=k, count=n) for k, n in rows])


@router.get("/occupations")
def occupations(request: Request, p: Population) -> Series:
    return counts(request, p, "name")


@router.get("/states")
def states(request: Request, p: Population) -> Series:
    return counts(request, p, "state")


@router.get("/salaries")
def salaries(request: Request, p: Population) -> Series:
    with demo_database(request).connect() as c:
        bins = Counter(
            v // 25000
            for v in c.scalars(
                select(p.c.annual_usd).where(p.c.annual_usd.is_not(None))
            )
        )
    return Series(
        items=[
            Count(label=f"${k * 25}k", count=bins[k])
            for k in range(min(bins, default=0), max(bins, default=-1) + 1)
        ]
    )


@router.get("/skills")
def skills(
    request: Request, p: Population, limit: Annotated[int, Query(ge=1, le=50)] = 8
) -> Series:
    key = s.skills.c.name
    q = (
        select(key, func.count())
        .select_from(p.join(s.links, p.c.id == s.links.c.job_id).join(s.skills))
        .group_by(key)
        .order_by(func.count().desc(), key)
        .limit(limit)
    )
    with demo_database(request).connect() as c:
        return Series(items=[Count(label=k, count=n) for k, n in c.execute(q)])
