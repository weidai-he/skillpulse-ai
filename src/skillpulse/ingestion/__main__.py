"""Run with uv run python -m skillpulse.ingestion."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import polars as pl

from skillpulse.db.connection import connect
from skillpulse.ingestion import benchmarks as ref
from skillpulse.ingestion.pipeline import ingest, normalize, report
from skillpulse.ingestion.sources import (
    Client,
    Reader,
    Row,
    adzuna,
    historic,
    local_file,
)


def crosswalk(path: Path | None) -> dict[str, tuple[str, str]]:
    if not path:
        return {}
    result = {}
    for r in pl.read_csv(path, infer_schema=False).to_dicts():
        key = r["county_fips"]
        if (
            key in result
            or not re.fullmatch("[0-9]{5}", key)
            or not re.fullmatch("[0-9]{5}", r["msa"])
            or not r["name"]
        ):
            raise ValueError("Invalid MSA crosswalk")
        result[key] = (r["msa"], " ".join(r["name"].split()))
    return result


def fingerprint(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "validate",
            "file",
            "usajobs",
            "adzuna",
            "onet",
            "oews",
            "cpi",
            "report",
        ],
    )
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--origin", choices=["synthetic", "real"], required=True)
    parser.add_argument("--path", type=Path)
    parser.add_argument("--source")
    parser.add_argument("--snapshot")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--series", default="1560")
    parser.add_argument("--query", default="data scientist")
    parser.add_argument("--msa-file", type=Path)
    parser.add_argument("--max-pages", type=int, default=10)
    parser.add_argument("--allow-local-storage", action="store_true")
    a = parser.parse_args()
    cmd = a.command
    synthetic = a.origin == "synthetic"
    if not re.fullmatch("[A-Za-z0-9_.-]{1,100}", a.dataset) or a.max_pages < 1:
        parser.error("Invalid dataset or page budget")
    if cmd in {"validate", "file", "oews"} and not a.path:
        parser.error("--path required")
    if a.path and cmd not in {"validate", "file", "oews", "onet"}:
        parser.error("Unsupported --path")
    metros = crosswalk(a.msa_file)
    if cmd == "validate":
        reader = local_file(a.path)
        counts: Counter[str] = Counter()
        cursor = ""
        while True:
            rows, cursor = reader(cursor)
            counts.update(normalize(r, metros, synthetic)["status"] for r in rows)
            if not cursor:
                break
        print(
            json.dumps(
                {
                    "dataset": a.dataset,
                    "origin": a.origin,
                    "rows": counts.total(),
                    "statuses": counts,
                }
            )
        )
        return int(bool(counts["invalid"] or not counts))
    engine = connect()
    try:
        if cmd != "report":
            if synthetic and not a.path:
                parser.error("Live providers require --origin real")
            source = cmd
            snapshot = a.snapshot
            params: Row = {}
            if a.path:
                params["sha256"] = fingerprint(a.path)
            client = Client(interval=10 if cmd == "adzuna" else 2)
            read: Reader
            if cmd == "file":
                if (
                    not a.source
                    or not re.fullmatch("[A-Za-z0-9_.-]{1,80}", a.source)
                    or not a.allow_local_storage
                ):
                    parser.error(
                        "Provide --source and confirm rights with --allow-local-storage"
                    )
                source = "file:" + a.source
                snapshot = snapshot or params["sha256"]
                read = local_file(a.path)
            elif cmd == "usajobs":
                if (
                    not a.start
                    or not a.end
                    or a.start > a.end
                    or not re.fullmatch("[0-9]{4}", a.series)
                ):
                    parser.error("Provide --start and --end and a four-digit series")
                params = {
                    "start": a.start.isoformat(),
                    "end": a.end.isoformat(),
                    "series": a.series,
                }
                read = historic(client, **params)
                snapshot = snapshot or f"{a.series}-{a.start}-{a.end}"
            elif cmd == "adzuna":
                params["query"] = a.query
                read = adzuna(client, a.query)
            else:
                if cmd == "onet" and not a.path:
                    snapshot = "31.1"

                def reference_page(cursor: str) -> tuple[list[Row], str]:
                    if cmd == "cpi":
                        return ref.cpi(client), ""
                    data = a.path.read_bytes() if a.path else client(ref.ONET)
                    return (ref.onet if cmd == "onet" else ref.oews)(data, snapshot), ""

                read = reference_page
            if not snapshot or not re.fullmatch("[A-Za-z0-9_.-]{1,80}", snapshot):
                parser.error(
                    "Supply a release or collection identifier with --snapshot"
                )
            ingest(
                engine,
                read,
                source=source,
                dataset=a.dataset,
                synthetic=synthetic,
                snapshot=snapshot,
                parameters=params,
                metros=metros,
                reference=cmd in {"cpi", "onet", "oews"},
                max_pages=a.max_pages,
            )
        quality = report(engine, a.dataset, synthetic)
        print(json.dumps(quality, indent=2))
        return 0 if quality["complete"] else 2
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - provider errors can contain credentials.
        print(
            json.dumps(
                {
                    "event": "intake_failed",
                    "type": type(exc).__name__,
                    "hint": "Check source access, schema and batch report.",
                }
            ),
            file=sys.stderr,
        )
        sys.exit(1)
