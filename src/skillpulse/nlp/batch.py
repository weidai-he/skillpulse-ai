"""Materialize accepted input text and run incremental extraction."""

import json
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from time import perf_counter
from urllib.parse import urlencode

from sqlalchemy import Engine, delete, insert, select, update

from skillpulse.ingestion.sources import Client, Row
from skillpulse.ingestion.store import batches
from skillpulse.ingestion.store import records as obs
from skillpulse.nlp.engine import Extractor, validate
from skillpulse.nlp.store import documents as docs
from skillpulse.nlp.store import mentions, runs


def federal_text(ids: list[str], windows: set[tuple[str, str, str]]) -> dict[str, str]:
    client = Client()
    texts = {}
    for series, start, end in sorted(windows):
        query = urlencode(
            {
                "PositionSeries": series,
                "StartPositionOpenDate": start,
                "EndPositionOpenDate": end,
            }
        )
        page = json.loads(
            client("https://data.usajobs.gov/api/historicjoa/announcementtext?" + query)
        )
        if (page.get("paging") or {}).get("next"):
            raise ValueError(
                "Use smaller federal intake windows to avoid truncated text"
            )
        for item in page["data"]:
            key = str(item["usajobsControlNumber"])
            if key in ids:
                texts[key] = "\n".join(
                    v
                    for k in [
                        "summary",
                        "duties",
                        "requirementsQualifications",
                        "requirementsEducation",
                    ]
                    if isinstance((v := item.get(k)), str) and v.strip()
                )
    return texts


def prepare(
    engine: Engine, dataset: str, synthetic: bool, fetch: bool = False
) -> dict[str, int]:
    with engine.connect() as c:
        rows = c.execute(
            select(obs, batches.c.source, batches.c.parameters)
            .join(batches)
            .where(
                batches.c.dataset == dataset,
                batches.c.synthetic == synthetic,
                batches.c.status == "complete",
                obs.c.status == "accepted",
                obs.c.verified.is_(True),
            )
        ).all()
        existing = set(c.scalars(select(docs.c.observation_id)))
    pending = [r for r in rows if r.id not in existing]
    fed = (
        federal_text(
            [r.external_id for r in pending if r.source == "usajobs"],
            {
                (r.parameters["series"], r.parameters["start"], r.parameters["end"])
                for r in pending
                if r.source == "usajobs"
            },
        )
        if fetch and not synthetic
        else {}
    )
    count = 0
    with engine.begin() as c:
        for r in pending:
            data = r.payload["input"]
            body = (
                fed.get(r.external_id)
                if r.source == "usajobs"
                else data.get("description")
            )
            if not body or not body.strip():
                continue
            text = data["title"] + "\n" + body.strip()
            c.execute(
                docs.insert().values(
                    observation_id=r.id,
                    body=text,
                    digest=sha256(text.encode()).hexdigest(),
                )
            )
            count += 1
    return {"accepted": len(rows), "new": count, "missing_text": len(pending) - count}


def inputs(engine: Engine, dataset: str, synthetic: bool) -> list[Row]:
    with engine.connect() as c:
        return [
            dict(r)
            for r in c.execute(
                select(docs, obs.c.external_id, obs.c.role, batches.c.source)
                .select_from(docs.join(obs).join(batches))
                .where(
                    batches.c.dataset == dataset,
                    batches.c.synthetic == synthetic,
                    batches.c.status == "complete",
                    obs.c.status == "accepted",
                    obs.c.verified.is_(True),
                )
                .order_by(docs.c.id)
            ).mappings()
        ]


def process(
    engine: Engine,
    dataset: str,
    synthetic: bool,
    extractor: Extractor,
    limit: int = 100,
    retry_failed: bool = False,
) -> dict[str, int]:
    summary: Counter[str] = Counter()
    for row in inputs(engine, dataset, synthetic):
        identity = {
            "document_id": row["id"],
            "method": extractor.method,
            "version": extractor.version,
        }
        with engine.connect() as c:
            prior = c.execute(select(runs).filter_by(**identity)).first()
        if prior and (prior.status == "complete" or not retry_failed):
            summary["skipped"] += 1
            continue
        if summary["complete"] + summary["failed"] >= limit:
            break
        start = perf_counter()
        error = None
        try:
            items = validate(row["body"], extractor.extract(row["body"]))
        except Exception as exc:  # noqa: BLE001 - isolate one document and redact provider details
            items = []
            error = type(exc).__name__
        status = "failed" if error else "complete"
        fields = {
            "status": status,
            "error": error,
            "elapsed_ms": (perf_counter() - start) * 1000,
            "usage": getattr(extractor, "usage", {}),
            "cost_usd": getattr(extractor, "cost_usd", 0.0),
            "created_at": datetime.now(UTC),
        }
        with engine.begin() as c:
            if prior:
                run = prior.id
                c.execute(update(runs).where(runs.c.id == run).values(**fields))
                c.execute(delete(mentions).where(mentions.c.run_id == run))
            else:
                run = c.execute(
                    insert(runs).values(**identity, **fields).returning(runs.c.id)
                ).scalar_one()
            if items:
                c.execute(
                    insert(mentions), [{"run_id": run, **m.model_dump()} for m in items]
                )
        summary[status] += 1
    return dict(summary)
