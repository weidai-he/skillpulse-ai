"""Atomic page commits and immutable, origin-scoped audit observations."""

import json
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from difflib import SequenceMatcher
from hashlib import sha256

from pydantic import ValidationError
from sqlalchemy import Connection, Engine, func, select

from skillpulse.ingestion.sources import Reader, Row
from skillpulse.ingestion.store import batches as b
from skillpulse.ingestion.store import records as o
from skillpulse.ingestion.store import references as refs
from skillpulse.processing.normalize import (
    ONET,
    Posting,
    classify,
    compensation,
    geography,
    words,
)


def digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def normalize(
    raw: Row, metros: dict[str, tuple[str, str]], synthetic: bool | None = None
) -> Row:
    try:
        p = Posting.model_validate(raw)
    except ValidationError as exc:
        return {
            "status": "invalid",
            "verified": False,
            "payload": {
                "issues": [[e["loc"], e["type"]] for e in exc.errors()],
                "hash": digest(raw),
            },
        }
    if (
        synthetic is not None
        and p.is_synthetic is not None
        and synthetic != p.is_synthetic
    ):
        raise ValueError("Conflicting origin indicators")
    status, place = geography(p, metros)
    role = classify(p.title)
    code = ONET.get(role or "")
    content = {
        "input": p.model_dump(mode="json"),
        "original_title": raw["title"],
        "location": place,
        "salary": compensation(p),
        "onet": code,
        "soc": code[:7] if code else None,
        "hash": digest(raw),
    }
    verified = status == "verified"
    if verified:
        status = "accepted" if role else "other_title"
    return {
        "external_id": p.external_id,
        "posted_on": p.posted_on,
        "role": role,
        "status": status,
        "verified": verified,
        "payload": content,
        "block": digest(
            [
                words(p.company),
                place.get("state"),
                words(place.get("city") or ""),
                place.get("mode"),
                role,
            ]
        ),
    }


def dedup(c: Connection, row: Row, source: str, dataset: str, synthetic: bool) -> None:
    if row["status"] != "accepted":
        return
    candidates = (
        select(o.c.id, o.c.payload, o.c.posted_on, o.c.external_id, b.c.source)
        .join(b)
        .where(
            b.c.synthetic == synthetic, b.c.dataset == dataset, o.c.status == "accepted"
        )
    )
    exact = c.execute(
        candidates.where(b.c.source == source, o.c.external_id == row["external_id"])
    ).first()
    if exact:
        row.update(status="duplicate_id", duplicate_of=exact.id)
        return
    current = row["payload"]["input"]
    for old in c.execute(candidates.where(o.c.block == row["block"]).order_by(o.c.id)):
        prev = old.payload["input"]
        days = abs((old.posted_on - row["posted_on"]).days)
        if days > 7 or prev["requisition"] != current["requisition"]:
            continue
        a, b_title = words(prev["title"]), words(current["title"])
        if any(
            prev[k] != current[k]
            for k in ("salary_min", "salary_max", "period", "currency", "basis")
        ):
            continue
        if not current["requisition"] and not (
            current["salary_min"] or current["salary_max"]
        ):
            continue
        if a == b_title and days == 0:
            row.update(status="duplicate_exact", duplicate_of=old.id)
            return
        if SequenceMatcher(None, a, b_title).ratio() >= 0.90:
            row.update(status="duplicate_near", duplicate_of=old.id)
            return


def ingest(
    engine: Engine,
    read: Reader,
    *,
    source: str,
    dataset: str,
    synthetic: bool,
    snapshot: str,
    parameters: Row,
    metros: dict[str, tuple[str, str]] | None = None,
    reference: bool = False,
    max_pages: int = 50,
    observation: Callable[[Connection, Row], Row] | None = None,
) -> int:
    identity = {
        "source": source,
        "dataset": dataset,
        "synthetic": synthetic,
        "snapshot": snapshot,
    }
    params = {
        **parameters,
        "rules": "2026.2",
        "metros": digest(metros or {}),
        "reference": reference,
    }
    with engine.begin() as c:
        batch = c.execute(select(b).filter_by(**identity)).first()
        if batch:
            if batch.parameters != params:
                raise ValueError("Snapshot parameters changed")
            if batch.status == "complete":
                return int(batch.id)
            batch_id, cursor, pages = batch.id, batch.cursor, batch.pages
        else:
            batch_id = c.execute(
                b.insert()
                .values(
                    **identity,
                    parameters=params,
                    cursor="",
                    pages=0,
                    status="started",
                    updated=datetime.now(UTC),
                )
                .returning(b.c.id)
            ).scalar_one()
            cursor, pages = "", 0
        offset = (
            c.scalar(
                select(func.count()).select_from(o).where(o.c.batch_id == batch_id)
            )
            or 0
        )
    try:
        seen = set()
        for _ in range(max_pages):
            seen.add(cursor)
            rows, next_cursor = read(cursor)
            if next_cursor and (not rows or next_cursor in seen):
                raise ValueError("Invalid pagination")
            now = datetime.now(UTC)
            with engine.begin() as c:
                # Serialize competing writers for the same dataset on PostgreSQL.
                if c.dialect.name == "postgresql":
                    lock = int(digest([dataset, synthetic])[:15], 16)
                    c.execute(select(func.pg_advisory_xact_lock(lock)))
                if c.scalar(select(b.c.pages).where(b.c.id == batch_id)) != pages:
                    raise ValueError("Checkpoint advanced in another worker")
                if reference:
                    if not rows:
                        raise ValueError("Empty reference release")
                    c.execute(
                        refs.insert(), [{**r, "batch_id": batch_id} for r in rows]
                    )
                else:
                    for raw in rows:
                        if observation is None:
                            row = normalize(raw, metros or {}, synthetic)
                            dedup(c, row, source, dataset, synthetic)
                        else:
                            row = observation(c, raw)
                        c.execute(
                            o.insert().values(
                                **row, batch_id=batch_id, position=offset, collected=now
                            )
                        )
                        offset += 1
                pages += 1
                c.execute(
                    b.update()
                    .where(b.c.id == batch_id)
                    .values(
                        cursor=next_cursor,
                        pages=pages,
                        status="partial" if next_cursor else "complete",
                        updated=now,
                        error=None,
                    )
                )
            if not next_cursor:
                break
            cursor = next_cursor
    except Exception as exc:
        with engine.begin() as c:
            c.execute(
                b.update()
                .where(b.c.id == batch_id, b.c.status != "complete")
                .values(
                    error=type(exc).__name__, status="failed", updated=datetime.now(UTC)
                )
            )
        raise
    return int(batch_id)


def report(engine: Engine, dataset: str, synthetic: bool) -> Row:
    with engine.connect() as c:
        batches = c.execute(
            select(b)
            .where(b.c.dataset == dataset, b.c.synthetic == synthetic)
            .order_by(b.c.id)
        ).all()
        if not batches:
            raise ValueError("Unknown dataset or origin")
        ids = [r.id for r in batches]
        coverage: Counter[str] = Counter()
        statuses: Counter[str] = Counter()
        roles: Counter[str] = Counter()
        verified = missing_salary = missing_experience = missing_annual = 0
        salary_sources: Counter[str] = Counter()
        first = last = None
        for row in c.execute(select(o, b.c.source).join(b).where(b.c.id.in_(ids))):
            coverage[row.source] += 1
            statuses[row.status] += 1
            verified += row.verified
            if row.status == "accepted":
                roles[row.role] += 1
                p = row.payload["input"]
                missing_salary += not (p["salary_min"] or p["salary_max"])
                salary = row.payload["salary"]
                missing_annual += not (
                    salary["annual_min_usd"] or salary["annual_max_usd"]
                )
                if p["salary_min"] or p["salary_max"]:
                    salary_sources[p["salary_source"]] += 1
                missing_experience += p["experience_years"] is None
                first = min(first, row.posted_on) if first else row.posted_on
                last = max(last, row.posted_on) if last else row.posted_on
        n = statuses["accepted"]
        return {
            "dataset": dataset,
            "is_synthetic": synthetic,
            "complete": all(r.status == "complete" for r in batches),
            "batches": [
                {
                    "source": r.source,
                    "snapshot": r.snapshot,
                    "pages": r.pages,
                    "status": r.status,
                    "error": r.error,
                    "updated": str(r.updated),
                }
                for r in batches
            ],
            "references": c.scalar(
                select(func.count()).select_from(refs).where(refs.c.batch_id.in_(ids))
            ),
            "total_collected": statuses.total(),
            "verified_us": verified,
            "excluded_international": statuses["international"],
            "ambiguous": statuses["ambiguous"],
            "duplicates": sum(
                v for k, v in statuses.items() if k.startswith("duplicate")
            ),
            "statuses": dict(statuses),
            "accepted": n,
            "missing_salary_rate": missing_salary / n if n else None,
            "missing_annual_usd_rate": missing_annual / n if n else None,
            "salary_sources": dict(salary_sources),
            "missing_experience_rate": missing_experience / n if n else None,
            "source_coverage": dict(coverage),
            "posted_from": first.isoformat() if first else None,
            "posted_through": last.isoformat() if last else None,
            "occupations": dict(roles),
        }
