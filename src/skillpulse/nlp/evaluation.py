"""Compare completed runs on a single frozen corpus without exposing text in metrics."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import polars as pl
from sqlalchemy import Engine, select

from skillpulse.ingestion.pipeline import digest, ingest
from skillpulse.ingestion.sources import Row, local_file
from skillpulse.nlp.batch import inputs
from skillpulse.nlp.engine import Evidence, validate
from skillpulse.nlp.store import mentions, runs
from skillpulse.nlp.taxonomy import CATEGORIES, GROUPS

FIXTURE = Path("tests/fixtures/requirements.json")


def fixtures(engine: Engine, dataset: str) -> None:
    cases = json.loads(FIXTURE.read_text(encoding="utf8"))
    with TemporaryDirectory() as tmp:
        for kind in ("csv", "parquet"):
            rows = [
                {
                    "external_id": r["id"],
                    "title": r["title"],
                    "description": r["description"],
                    "country": "US",
                    "state": r["state"],
                    "company": "Synthetic employer " + r["id"],
                    "is_synthetic": True,
                    "posted_on": "2026-01-01",
                }
                for r in cases
                if r["source"] == kind
            ]
            frame = pl.DataFrame(rows)
            path = Path(tmp) / ("fixtures." + kind)
            if kind == "csv":
                frame.write_csv(path)
            else:
                frame.write_parquet(path)
            ingest(
                engine,
                local_file(path),
                dataset=dataset,
                source="file:" + kind,
                synthetic=True,
                snapshot="requirements-v1",
                parameters={"fixture": digest(rows)},
            )


def annotate(engine: Engine, dataset: str, synthetic: bool, path: Path) -> None:
    records = inputs(engine, dataset, synthetic)
    if not records:
        raise ValueError("No eligible text")
    with path.open("x", encoding="utf8") as out:
        for r in records:
            out.write(
                json.dumps(
                    {
                        "id": r["observation_id"],
                        "digest": r["digest"],
                        "source": r["source"],
                        "role": r["role"],
                        "body": r["body"],
                        "reviewers": [],
                        "adjudicated": False,
                        "labels": [],
                    }
                )
                + "\n"
            )


type Pair = tuple[str, str]


def references(
    rows: list[Row], synthetic: bool, path: Path | None
) -> dict[int, set[Pair]]:
    refs: dict[int, set[Pair]] = {}
    if path is None:
        if not synthetic:
            raise ValueError("Human review required for real corpus scoring")
        cases = {r["id"]: r for r in json.loads(FIXTURE.read_text(encoding="utf8"))}
        if len(rows) != len(cases) or {r["external_id"] for r in rows} != set(cases):
            raise ValueError("Fixture population mismatch")
        for r in rows:
            case = cases[r["external_id"]]
            if r["body"] != case["title"] + "\n" + case["description"]:
                raise ValueError("Fixture text changed")
            refs[r["id"]] = {(s["value"], s["priority"]) for s in case["expected"]}
        return refs
    labels = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    by_id = {r["id"]: r for r in labels}
    if len(labels) != len(rows) or set(by_id) != {r["observation_id"] for r in rows}:
        raise ValueError("Incomplete review")
    for r in rows:
        a = by_id[r["observation_id"]]
        if (
            a["digest"] != r["digest"]
            or a["body"] != r["body"]
            or a["adjudicated"] is not True
            or len({s.strip() for s in a["reviewers"] if s.strip()}) < 2
        ):
            raise ValueError("Unverified or stale annotations")
        items = validate(r["body"], [Evidence.model_validate(x) for x in a["labels"]])
        refs[r["id"]] = {(m.value, m.priority) for m in items if m.kind == "skill"}
    return refs


def metrics(counts: Counter[str]) -> Row:
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
    }


def evaluate(
    engine: Engine, dataset: str, synthetic: bool, path: Path | None = None
) -> Row:
    rows = inputs(engine, dataset, synthetic)
    if not rows:
        raise ValueError("No evaluation inputs")
    refs = references(rows, synthetic, path) if synthetic or path else {}
    result: Row = {
        "dataset": dataset,
        "synthetic": synthetic,
        "documents": len(rows),
        "manifest": digest(sorted(r["digest"] for r in rows)),
        "reference": "reviewed"
        if path
        else "synthetic expectations"
        if synthetic
        else "pending",
        "methods": {},
    }
    groups: dict[str, list[Row]] = defaultdict(list)
    with engine.connect() as c:
        for run in c.execute(
            select(runs).where(runs.c.document_id.in_([r["id"] for r in rows]))
        ).mappings():
            groups[run["method"] + "/" + run["version"]].append(dict(run))
        for key, group in groups.items():
            out: Row = {
                "completed": sum(r["status"] == "complete" for r in group),
                "failed": sum(r["status"] == "failed" for r in group),
            }
            result["methods"][key] = out
            if out["completed"] != len(rows):
                continue
            out["median_ms"] = median(r["elapsed_ms"] for r in group)
            out["total_ms"] = sum(r["elapsed_ms"] for r in group)
            out["api_usd"] = (
                sum(float(r["cost_usd"]) for r in group)
                if all(r["cost_usd"] is not None for r in group)
                else None
            )
            counts: dict[str, Counter[str]] = defaultdict(Counter)
            errors: Counter[str] = Counter()
            kinds: Counter[str] = Counter()
            for r in group:
                predicted: set[Pair] = set()
                for m in c.execute(
                    select(mentions).where(mentions.c.run_id == r["id"])
                ):
                    kinds[m.kind] += 1
                    if m.kind == "skill":
                        predicted.add((m.value, m.priority))
                if refs:
                    gold = refs[r["document_id"]]
                    for pair in predicted | gold:
                        status = (
                            "tp"
                            if pair in predicted and pair in gold
                            else "fp"
                            if pair in predicted
                            else "fn"
                        )
                        counts["overall"][status] += 1
                        counts[CATEGORIES[pair[0]]][status] += 1
                    errors["missed"] += len(
                        {x for x, _ in gold} - {x for x, _ in predicted}
                    )
                    errors["extra"] += len(
                        {x for x, _ in predicted} - {x for x, _ in gold}
                    )
                    errors["priority"] += sum(
                        any(x == v for x, _ in predicted) for v, _ in gold - predicted
                    )
            out["mentions"] = dict(kinds)
            if refs:
                out["errors"] = dict(errors)
                out["metrics"] = {
                    name: metrics(counts[name]) for name in ["overall", *GROUPS]
                }
    return result
