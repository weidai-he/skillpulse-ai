"""Approved factual snapshots. Reuse the standard ETL checkpoint and decision ledger."""

import argparse
import json
import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import polars as pl
from pydantic import TypeAdapter
from sqlalchemy import Connection, Engine, select

from skillpulse.db.connection import connect
from skillpulse.ingestion.ats import Board
from skillpulse.ingestion.pipeline import digest, ingest
from skillpulse.ingestion.sources import Page, Row
from skillpulse.ingestion.store import batches as b
from skillpulse.ingestion.store import records as o
from skillpulse.ingestion.store import references as refs
from skillpulse.processing.normalize import words
from skillpulse.processing.private import prepare

ROOT = "https://storage.stapply.ai/jobs/v1/"
FIELDS = [
    "global_id",
    "url",
    "title",
    "company",
    "ats_type",
    "ats_id",
    "location",
    "country_iso",
    "region",
    "is_remote",
    "salary_min",
    "salary_max",
    "salary_currency",
    "salary_period",
    "posted_at",
    "requisition_id",
    "fetched_at",
    "workplace_type",
    "locations",
    "compensation_components",
    "is_stale",
]
PATTERN = "(?i)data scien|data analy|data engin|machine learning|ai engineer|applied scien|research scien|business intelligence|ml engineer|bi analyst"
PROVIDERS = ("greenhouse", "lever")
FED = "federal-1560-2024-25"
REGISTRY = Path("infrastructure/employers.json")
log = logging.getLogger("skillpulse.intake")


def registry(path: Path) -> list[Board]:
    boards = TypeAdapter(list[Board]).validate_json(path.read_bytes())
    seen = set()
    for x in boards:
        if not x.enabled:
            continue
        host = {"greenhouse": "job-boards.greenhouse.io", "lever": "jobs.lever.co"}.get(
            x.provider
        )
        key = x.provider, x.company
        if (
            not host
            or x.careers_url != f"https://{host}/{x.board}"
            or x.verification != "official"
            or not x.checked_at
            or x.sector != "Private"
            or x.collection not in ("pilot", "expansion")
            or key in seen
        ):
            raise ValueError(f"Invalid approval for {x.company}")
        seen.add(key)
    return boards


def projection(provider: str, path: Path) -> None:
    if provider not in PROVIDERS:
        raise ValueError("Unapproved feed")
    if path.exists():
        return
    data = (
        pl.scan_parquet(ROOT + provider + "/jobs.parquet")
        .select(FIELDS)
        .filter(pl.col("country_iso") == "US", pl.col("title").str.contains(PATTERN))
        .collect()
    )
    if not data.height or set(data["ats_type"]) != {provider}:
        raise ValueError("Snapshot schema mismatch")
    temp = path.with_suffix(".partial")
    data.write_parquet(temp)
    temp.replace(path)


def check_directory(boards: list[Board], directory: str) -> None:
    """Verify the crosswalk independently of the manual board review."""
    columns = ["ats", "name", "slug", "url"]
    entries = set(pl.scan_parquet(directory).select(columns).collect().iter_rows())
    for x in boards:
        if x.enabled and (x.provider, x.company, x.board, x.careers_url) not in entries:
            raise ValueError(f"Recheck board mapping for {x.company}")


def decision(c: Connection, row: Row, dataset: str, source: str) -> Row:
    if row["status"] != "accepted":
        return row
    p = row["payload"]
    raw = p["input"]
    row["block"] = digest([words(raw["company"]), row["role"]])
    candidates = (
        select(o, b.c.source)
        .join(b)
        .where(
            b.c.dataset == dataset,
            b.c.synthetic.is_(False),
            o.c.status == "accepted",
            o.c.block == row["block"],
        )
        .order_by(o.c.id)
    )
    for old in c.execute(candidates):
        prev = old.payload["input"]
        same_id = (
            old.source == source
            and old.external_id == row["external_id"]
            and p["board"] == old.payload["board"]
        )
        same_req = raw["requisition"] and raw["requisition"] == prev["requisition"]
        exact = p["content_hash"] == old.payload["content_hash"]
        near = (
            words(p["evidence"]) == words(old.payload["evidence"])
            and abs((row["posted_on"] - old.posted_on).days) <= 14
            and SequenceMatcher(None, words(raw["title"]), words(prev["title"])).ratio()
            >= 0.91
        )
        if same_id or same_req or exact or near:
            row.update(
                status="duplicate_id"
                if same_id
                else "duplicate_exact"
                if exact or same_req
                else "duplicate_near",
                duplicate_of=old.id,
            )
            break
    return row


def process(
    engine: Engine,
    dataset: str,
    day: date,
    provider: str,
    path: Path,
    boards: list[Board],
) -> None:
    enabled = {x.company: x for x in boards if x.provider == provider and x.enabled}
    data = pl.read_parquet(path, columns=FIELDS).filter(
        pl.col("company").is_in(list(enabled))
    )
    if (
        data.is_empty()
        or set(data["ats_type"]) != {provider}
        or set(data["country_iso"]) != {"US"}
    ):
        raise ValueError("Empty or inconsistent selection")
    source = "stapply:" + provider

    def read(cursor: str) -> Page:
        start = int(cursor or 0)
        rows = data.slice(start, 100).to_dicts()
        end = start + len(rows)
        return rows, str(end) if end < data.height else ""

    def record(c: Connection, r: Row) -> Row:
        try:
            if (
                not r["ats_id"]
                or not r["title"]
                or not r["fetched_at"]
                or datetime.fromisoformat(r["fetched_at"]).date() > day
            ):
                raise ValueError("Invalid identity or vintage")
            row = prepare(r, enabled[r["company"]], day)
        except (KeyError, ValueError, TypeError, AttributeError):
            return {
                "status": "invalid",
                "verified": False,
                "payload": {"hash": digest(r)},
            }
        return decision(c, row, dataset, source)

    ingest(
        engine,
        read,
        source=source,
        dataset=dataset,
        synthetic=False,
        snapshot=str(day),
        parameters={
            "selection": digest(data.to_dicts()),
            "registry": digest([x.model_dump() for x in enabled.values()]),
            "provider": provider,
            "ruleset": "private-v1",
        },
        observation=record,
        max_pages=1000,
    )


def ledger(engine: Engine, dataset: str) -> list[Any]:
    with engine.connect() as c:
        ids = dict(
            c.execute(
                select(b.c.id, b.c.source).where(
                    b.c.dataset == dataset,
                    b.c.synthetic.is_(False),
                    b.c.status == "complete",
                    b.c.source.in_(["stapply:" + p for p in PROVIDERS]),
                )
            )
            .tuples()
            .all()
        )
        if sorted(ids.values()) != sorted("stapply:" + p for p in PROVIDERS):
            raise ValueError("Require both completed partitions")
        return list(
            c.execute(
                select(o, b.c.source, b.c.snapshot)
                .join(b)
                .where(o.c.batch_id.in_(ids))
                .order_by(o.c.id)
            )
        )


def salary_info(r: Any) -> tuple[str, list[Row]]:
    parts = [
        t
        for t in r.payload["tiers"]
        if t.get("source") == "employer"
        and t.get("currency") == "USD"
        and (t.get("minimum") or t.get("maximum"))
    ]
    return (
        "Missing"
        if not parts
        else "Explicit base"
        if any(t["basis"] == "base" for t in parts)
        else "Reported range"
    ), parts


def rate(n: int, d: int) -> Row:
    return {"n": n, "denominator": d, "percent": round(100 * n / d, 2) if d else None}


def quality(rows: list[Any]) -> Row:
    ads = [r for r in rows if r.status == "accepted"]
    pay = [salary_info(r)[1] for r in ads]

    def annual(t: Row) -> bool:
        return bool(t.get("annual_min_usd") and t.get("annual_max_usd"))

    salary = {
        "disclosure": rate(sum(bool(p) for p in pay), len(ads)),
        "verified_base": rate(
            sum(
                any(
                    annual(t) and t["basis"] == "base" and t["confidence"] == "high"
                    for t in p
                )
                for p in pay
            ),
            len(ads),
        ),
        "annual_range": rate(sum(any(annual(t) for t in p) for p in pay), len(ads)),
        "tiers": sum(map(len, pay)),
        "multitier": sum(len(p) > 1 for p in pay),
        "unknown_period": sum(not t.get("period") for p in pay for t in p),
    }
    employers = Counter(r.payload["input"]["company"] for r in ads)
    industries = Counter(r.payload["industry"] for r in ads)
    dates = sorted(str(r.posted_on) for r in ads)

    def missing(source: str) -> Row:
        selected = [r for r in ads if r.source == source]
        return {
            "pay": rate(sum(not salary_info(r)[1] for r in selected), len(selected)),
            "state": rate(
                sum(not r.payload["location"].get("state") for r in selected),
                len(selected),
            ),
            "experience": rate(len(selected), len(selected)),
        }

    return {
        "fetched": len(rows),
        "verified": sum(r.verified for r in rows),
        "relevant": sum(bool(r.role and r.verified) for r in rows),
        "unique": len(ads),
        "decisions": Counter(r.status for r in rows),
        "duplicate": rate(
            sum(r.status.startswith("duplicate") for r in rows), len(rows)
        ),
        "quarantine": rate(
            sum(r.payload.get("geo") in ("multi_location", "ambiguous") for r in rows),
            len(rows),
        ),
        "salary": salary,
        "employers": len(employers),
        "employer_counts": employers,
        "largest_employer": rate(max(employers.values(), default=0), len(ads)),
        "industries": industries,
        "largest_industry": rate(max(industries.values(), default=0), len(ads)),
        "states": Counter(r.payload["location"].get("state") or "Unknown" for r in ads),
        "roles": Counter(r.role for r in ads),
        "dates": dates[:: max(1, len(dates) - 1)],
        "source_missing": {s: missing(s) for s in sorted({r.source for r in rows})},
    }


def history(engine: Engine) -> Row:
    life: Row = {}
    with engine.connect() as c:
        q = (
            select(o, b.c.source, b.c.snapshot)
            .join(b)
            .where(
                b.c.dataset.like("private-v1-%"),
                b.c.synthetic.is_(False),
                b.c.status == "complete",
                b.c.source.in_(["stapply:" + p for p in PROVIDERS]),
            )
            .order_by(b.c.snapshot, o.c.id)
        )
        for r in c.execute(q):
            if not r.external_id:
                continue
            key = "/".join([r.source, r.payload["board"], r.external_id])
            t = str(r.collected)
            rec = life.setdefault(key, {"first_seen": t, "events": []})
            rec.update(last_seen=t)
            rec["events"].append(
                {
                    "snapshot": r.snapshot,
                    "status": r.status,
                    "version": r.payload["version"],
                    "collected": t,
                }
            )
    return life


def published(engine: Engine) -> dict[str, str]:
    with engine.connect() as c:
        return {
            r.dataset: r.payload["hash"]
            for r in c.execute(
                select(b.c.dataset, refs.c.payload)
                .join(b)
                .where(
                    b.c.source == "private-review",
                    b.c.status == "complete",
                    b.c.synthetic.is_(False),
                    refs.c.series == "private-v1",
                )
            )
        }


def fingerprint(rows: list[Any]) -> str:
    return digest(
        [(r.source, r.snapshot, r.status, r.external_id, r.payload) for r in rows]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "verify",
            "pilot",
            "full",
            "incremental",
            "validate",
            "dedup",
            "snapshot",
            "coverage",
        ],
    )
    parser.add_argument(
        "--day", type=date.fromisoformat, default=datetime.now(UTC).date()
    )
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--directory", default=ROOT + "companies.parquet")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--review")
    parser.add_argument("--excluded-invalid", type=int, default=0)
    parser.add_argument("--workers", type=int, choices=[1, 2], default=1)
    args = parser.parse_args()
    boards = registry(args.registry)
    if args.command in ("verify", "full", "pilot", "incremental"):
        check_directory(boards, args.directory)
    if args.command == "verify":
        print(json.dumps(Counter(x.collection for x in boards)))
        return
    pilot = args.command == "pilot" or args.pilot
    if pilot:
        boards = [x for x in boards if x.collection == "pilot"]
    dataset = ("pilot" if pilot else "private") + "-v1-" + str(args.day)
    engine = connect()
    out = Path("reports") / dataset
    out.mkdir(exist_ok=True, parents=True)
    if args.command in ("pilot", "full", "incremental"):
        if not pilot and not any(k.startswith("pilot-v1-") for k in published(engine)):
            parser.error("Review and snapshot the pilot first")

        def fetch(p: str) -> Path:
            path = Path("data/raw") / f"{p}-{args.day}.parquet"
            if not path.exists() and args.day != datetime.now(UTC).date():
                raise ValueError("Historical projection unavailable")
            projection(p, path)
            return path

        failed = False
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            pending = {p: pool.submit(fetch, p) for p in PROVIDERS}
            for p, f in pending.items():
                try:
                    process(engine, dataset, args.day, p, f.result(), boards)
                except (OSError, ValueError, pl.exceptions.PolarsError) as e:
                    failed = True
                    log.error(json.dumps({"provider": p, "error": type(e).__name__}))
                    continue
        if failed:
            parser.error("Incomplete collection. Retry this vintage before review.")
    rows = ledger(engine, dataset)
    info = quality(rows)
    h = fingerprint(rows)
    info.update(dataset=dataset, hash=h)
    for name, value in [
        ("quality", info),
        ("salary", info["salary"]),
        ("history", history(engine)),
        (
            "review",
            [
                {"id": r.id, "decision": r.status, "payload": r.payload}
                for r in rows
                if r.status != "accepted"
            ],
        ),
    ]:
        (out / f"{name}.json").write_text(json.dumps(value, indent=2), encoding="utf8")
    print(
        json.dumps(
            {
                k: v
                for k, v in info.items()
                if k not in ("employer_counts", "industries", "states", "roles")
            }
        )
    )
    if args.command == "snapshot":
        if (
            h != args.review
            or not info["unique"]
            or info["decisions"]["invalid"] != args.excluded_invalid
        ):
            parser.error(
                "Require reviewed hash, reconciled exclusions and nonempty sample"
            )
        ingest(
            engine,
            lambda _: (
                [
                    {
                        "series": "private-v1",
                        "period": str(args.day),
                        "payload": {"hash": h, "count": info["unique"]},
                    }
                ],
                "",
            ),
            source="private-review",
            dataset=dataset,
            synthetic=False,
            snapshot=str(args.day),
            parameters={"hash": h},
            reference=True,
        )
    engine.dispose()


if __name__ == "__main__":
    main()
