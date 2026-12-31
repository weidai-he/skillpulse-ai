"""Closed numerical tools. Never accept SQL, expressions, or arbitrary fields."""

from sqlalchemy import Connection, distinct, func, select

from skillpulse.ai.search import Filters, Row
from skillpulse.ai.store import docs, tags
from skillpulse.api.prediction import Posting, predict
from skillpulse.api.statistics import snapshot


def demand(c: Connection, f: Filters, skill: str | None) -> list[Row]:
    stmt = (
        select(tags.c.skill, func.count(distinct(tags.c.doc)).label("n"))
        .join(docs)
        .where(f.where())
    )
    if skill:
        stmt = stmt.where(tags.c.skill == skill)
    return [
        dict(r._mapping)
        for r in c.execute(
            stmt.group_by(tags.c.skill)
            .order_by(func.count(distinct(tags.c.doc)).desc(), tags.c.skill)
            .limit(10)
        )
    ]


def occupations(c: Connection, f: Filters) -> list[Row]:
    d = docs.c
    return [
        dict(r._mapping)
        for r in c.execute(
            select(d.occupation, func.count().label("n"))
            .where(f.where())
            .group_by(d.occupation)
            .order_by(d.occupation)
        )
    ]


def salaries(c: Connection, f: Filters) -> Row:
    col = docs.c.salary
    where = f.where()
    n = c.scalar(select(func.count(col)).where(where))
    if not n or n < 5:
        return {"disclosed": n}

    def quantile(p: float) -> float:
        pos = (n - 1) * p
        lower = int(pos)
        rows = list(
            c.scalars(
                select(col)
                .where(where, col.is_not(None))
                .order_by(col)
                .offset(lower)
                .limit(2)
            )
        )
        return float(rows[0] + (rows[-1] - rows[0]) * (pos - lower))

    return {
        "disclosed": n,
        "q25": quantile(0.25),
        "median": quantile(0.5),
        "q75": quantile(0.75),
    }


def estimate(skill: str) -> Row | None:
    release = snapshot()
    model = release["salary"]
    for r in model["estimates"]:
        if r["skill"] == skill:
            return {
                "context": {
                    "source": "USAJOBS 1560, Phase 5 screened study",
                    "snapshot": release["meta"]["snapshot"],
                    "filters": {
                        "occupation": "Data Scientist",
                        "pay": "usable midpoint",
                    },
                    "dates": ["2024", "2025"],
                    "n": model["n"],
                    "limitations": "Adjusted observational association only. No test passed 5% FDR. No causal interpretation.",
                },
                "estimate": r,
                "citation": "/api/v1/statistics/salary",
            }
    return None


def prediction(post: Posting) -> Row:
    result = predict(post)
    if (
        result["dataset"] != "federal-1560-2024-25"
        or post.target != "proxy"
        or result.get("training_snapshot") != snapshot()["meta"]["snapshot"]
    ):
        raise LookupError("No approved model card")
    return {
        "prediction": result,
        "citation": "docs/phase6.md",
        "context": {
            "source": "USAJOBS 1560, Phase 6 research proxy",
            "filters": post.model_dump(),
            "dates": ["2024-01", "2024-09"],
            "n": result["fit_count"],
            "limitations": result["limitations"],
        },
    }
