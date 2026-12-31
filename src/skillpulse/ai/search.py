"""Bound search predicates, independent rank lists, and reciprocal rank fusion."""

import math
import re
from datetime import date
from typing import Any, Literal, Self

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict, Field, model_validator

from skillpulse.ai.encoder import VERSION, encode
from skillpulse.ai.store import docs, tags
from skillpulse.db.schema import STATES

type Row = dict[str, Any]
type Method = Literal["lexical", "vector", "hybrid"]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class Filters(Input):
    state: str | None = None
    occupation: str | None = Field(default=None, min_length=2, max_length=60)
    seniority: str | None = Field(default=None, min_length=2, max_length=24)
    arrangement: Literal["remote", "hybrid", "onsite", "Unknown"] | None = None
    start: date | None = None
    end: date | None = None
    minimum: float | None = Field(default=None, ge=0)
    maximum: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def valid(self) -> Self:
        if self.state is not None and self.state not in STATES:
            raise ValueError("Unsupported state")
        if self.start and self.end and self.start > self.end:
            raise ValueError("Reversed dates")
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise ValueError("Reversed salary bounds")
        return self

    def where(self) -> Any:
        d = docs.c
        clauses = [d.kind == "job", d.version == VERSION]
        for k in ("state", "occupation", "seniority", "arrangement"):
            if (value := getattr(self, k)) is not None:
                clauses.append(d[k] == value)
        for column, lower, upper in (
            (d.posted, self.start, self.end),
            (d.salary, self.minimum, self.maximum),
        ):
            if lower is not None:
                clauses.append(column >= lower)
            if upper is not None:
                clauses.append(column <= upper)
        return sa.and_(*clauses)


class Search(Input):
    query: str = Field(min_length=2, max_length=400)
    filters: Filters = Field(default_factory=Filters)
    method: Method = "hybrid"
    k: int = Field(default=5, ge=1, le=20, strict=True)


def provenance(c: sa.Connection, f: Filters) -> Row:
    d = docs.c
    n, a, b = c.execute(
        sa.select(sa.func.count(), sa.func.min(d.posted), sa.func.max(d.posted)).where(
            f.where()
        )
    ).one()
    stamp = c.scalar(
        sa.select(d.snapshot).where(d.kind == "job", d.version == VERSION).limit(1)
    )
    if not stamp:
        raise LookupError("No published index")
    from skillpulse.api.statistics import snapshot

    reviewed = snapshot()["meta"]
    return {
        "source": "USAJOBS 1560, verified U.S. historical postings",
        "snapshot": stamp,
        "collected": sorted({b["collected"][:10] for b in reviewed["batches"]})
        if stamp == reviewed["snapshot"]
        else [],
        "encoder": VERSION,
        "filters": f.model_dump(exclude_none=True, mode="json"),
        "n": n,
        "dates": [str(a), str(b)] if n else [],
        "limitations": "Federal sample only. Tags can miss requirements. Salary filters use employer annual USD midpoints of unknown basis. No national totals or current vacancies.",
    }


def lexical(c: sa.Connection, q: Search, limit: int) -> list[str]:
    terms = list(dict.fromkeys(re.findall("[a-z0-9]+", q.query.lower())))[:24]
    if not terms:
        return []
    d = docs.c
    stmt = sa.select(d.key).where(q.filters.where())
    if c.dialect.name == "postgresql":
        english: sa.ColumnClause[str] = sa.literal_column("'english'")
        vector = sa.func.to_tsvector(english, d.body)
        query = sa.func.to_tsquery(english, " | ".join(terms))
        stmt = stmt.where(vector.op("@@")(query)).order_by(
            sa.func.ts_rank_cd(vector, query).desc(), d.key
        )
    else:
        ft = sa.table("career_fts", sa.column("key"))
        stmt = (
            stmt.join(ft, d.key == ft.c.key)
            .where(
                sa.text("career_fts MATCH :terms").bindparams(
                    terms=" OR ".join(f'"{t}"' for t in terms)
                )
            )
            .order_by(sa.literal_column("bm25(career_fts)"), d.key)
        )
    return list(c.scalars(stmt.limit(limit)))


def nearest(c: sa.Connection, q: Search, limit: int) -> dict[str, float]:
    d = docs.c
    v = encode([q.query])[0]
    if c.dialect.name == "postgresql":
        distance = d.embedding.cosine_distance(v)
        rows = c.execute(
            sa.select(d.key, distance)
            .where(q.filters.where())
            .order_by(distance, d.key)
            .limit(limit)
        )
        return {key: 1 - float(dist) for key, dist in rows}
    scores = {
        key: math.sumprod(v, vec)
        for key, vec in c.execute(
            sa.select(d.key, d.embedding).where(q.filters.where())
        )
    }
    return dict(sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:limit])


def fuse(*lists: list[str]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for keys in lists:
        for i, key in enumerate(keys, 1):
            scores[key] = scores.get(key, 0) + 1 / (60 + i)
    return dict(sorted(scores.items(), key=lambda x: (-x[1], x[0])))


def retrieve(c: sa.Connection, q: Search, depth: int | None = None) -> list[Row]:
    limit = max(50, depth or q.k)
    lex = lexical(c, q, limit) if q.method != "vector" else []
    vec = nearest(c, q, limit) if q.method != "lexical" else {}
    scores = fuse(lex, list(vec))
    keys = list(scores)[: depth or q.k]
    d = docs.c
    data = {
        r.key: dict(r._mapping)
        for r in c.execute(
            sa.select(
                d.key,
                d.occupation,
                d.state,
                d.posted,
                d.seniority,
                d.arrangement,
                d.salary,
                d.experience,
            ).where(d.key.in_(keys))
        )
    }
    for key in keys:
        data[key].update(
            required=[],
            preferred=[],
            unspecified=[],
            cosine=vec.get(key),
            rrf=scores[key],
            citation="https://www.usajobs.gov/job/" + key.split("/")[-1],
        )
    for r in c.execute(
        sa.select(tags).where(tags.c.doc.in_(keys)).order_by(tags.c.skill)
    ):
        data[r.doc][r.priority].append(r.skill)
    return [data[k] for k in keys]
