"""Rebuild Phase 11.5 aggregate evidence from reviewed local releases, without fitting."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median
from typing import Any

from sqlalchemy import create_engine

from skillpulse.analytics.cohort import Job, cohort
from skillpulse.api.statistics import snapshot
from skillpulse.ingestion.private import FED, ledger, quality, salary_info

DOC = Path("docs")
PRIVATE = "private-v1-2026-12-30"
COMBINED = PRIVATE.replace("private", "combined")
type Row = dict[str, Any]


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def read(name: str) -> Row:
    result: Row = json.loads((DOC / f"{name}.json").read_text(encoding="utf8"))
    return result


def evaluations(key: str) -> Row:
    study = snapshot()
    ml = read("phase6-evaluation")
    rag = read("retrieval-postgres")
    career = read("career-evaluation")
    require(
        all(
            k == key
            for k in [
                study["meta"]["snapshot"],
                ml["meta"]["snapshot"],
                rag["context"]["snapshot"],
                career["snapshot"],
            ]
        ),
        "Federal artifact mismatch",
    )
    sal = study["salary"]
    require(
        ml["target"] == "proxy"
        and ml["selected"] == "xgb"
        and all(t["n"] == 27 for t in ml["test"].values()),
        "Unexpected ML evaluation",
    )
    queries = rag["details"]["hybrid"]
    ndcg = mean(r["ndcg"] for r in queries)
    require(
        abs(ndcg - rag["summary"]["hybrid"]["ndcg"]) < 1e-8 and rag["k"] == 5,
        "Retrieval mismatch",
    )
    return {
        "regression_n": sal["n"],
        "tests": len(sal["estimates"]),
        "discoveries": sum(r["bh_q"] <= 0.05 for r in sal["estimates"]),
        "models": len(ml["test"]),
        "test_n": ml["counts"][-1],
        "xgb_mae": round(ml["test"]["xgb"]["mae"]),
        "median_mae": round(ml["test"]["global"]["mae"]),
        "queries": len(queries),
        "ndcg5": round(ndcg, 3),
        "passed": sum(x["passed"] for x in career["cases"]),
        "probes": len(career["cases"]),
        "probe_cost": career["external_cost_usd"],
    }


def describe(jobs: list[Job], meta: Row) -> Row:
    counts = {
        field: dict(Counter(getattr(j, field) for j in jobs).most_common())
        for field in (
            "sector",
            "source",
            "role",
            "state",
            "industry",
            "arrangement",
            "provenance",
            "seniority",
            "collected",
        )
    }
    employers = Counter(j.employer for j in jobs if j.employer)
    return {
        "version": meta["dataset"],
        "hash": meta["snapshot"],
        "n": len(jobs),
        "first": str(min(j.posted for j in jobs)),
        "last": str(max(j.posted for j in jobs)),
        "employers": len(employers),
        "jurisdictions": len(set(counts["state"]) - {"Unknown"}),
        "coverage": {
            "Largest employer label": max(employers.values()),
            "Top five employer labels": sum(
                sorted(employers.values(), reverse=True)[:5]
            ),
            "Reported USD bounds": sum(j.provenance != "Missing" for j in jobs),
            "Single usable annualized range": sum(j.midpoint is not None for j in jobs),
            "No usable midpoint": sum(j.midpoint is None for j in jobs),
            "Missing state": counts["state"].get("Unknown", 0),
            "Missing metro": sum(j.metro == "Unknown" for j in jobs),
            "Missing experience years": sum(j.years is None for j in jobs),
            "Missing arrangement": counts["arrangement"].get("Unknown", 0),
            "Missing text": sum(not j.text for j in jobs),
            "No completed extraction": sum(not j.extracted for j in jobs),
        },
        **counts,
    }


def audit() -> Row:
    engine = create_engine(
        "sqlite:///file:data/processed/intake.sqlite?mode=ro&uri=true"
    )
    try:
        groups = [cohort(engine, dataset=d) for d in (FED, PRIVATE, COMBINED)]
        rows = ledger(engine, PRIVATE)
    finally:
        engine.dispose()
    for jobs, meta in groups:
        require(
            not meta["is_synthetic"] and len({j.key for j in jobs}) == len(jobs),
            "Duplicate or synthetic",
        )
    require(
        {j.key for j in groups[2][0]}
        == {j.key for jobs, _ in groups[:2] for j in jobs},
        "Union mismatch",
    )
    cohorts = [describe(j, m) for j, m in groups]
    f, p, c = cohorts
    approved = read(PRIVATE)
    q = quality(rows)
    require(
        all(q[k] == v for k, v in approved.items() if k in q)
        and approved["hash"] == groups[1][1]["private_hash"],
        "Private report drift",
    )
    parts = [
        (r.payload["input"]["company"], salary_info(r)[1])
        for r in rows
        if r.status == "accepted"
    ]
    bases = [
        (employer, t)
        for employer, ts in parts
        if len(ts) == 1
        for t in ts
        if t.get("basis") == "base"
        and t.get("confidence") == "high"
        and t.get("annual_min_usd")
        and t.get("annual_max_usd")
    ]
    require(
        len(bases) == q["salary"]["verified_base"]["n"] and len(parts) == p["n"],
        "Base tier ambiguity",
    )
    ranges: Row = {}
    samples: list[tuple[str, list[tuple[float, float]]]] = [
        (
            "Federal annual, basis unknown",
            [
                (j.low, j.high)
                for j in groups[0][0]
                if j.low is not None and j.high is not None
            ],
        ),
        (
            "Private explicit annual base",
            [(float(t["minimum"]), float(t["maximum"])) for _, t in bases],
        ),
    ]
    for name, sample in samples:
        require(len(sample) >= 20, "Small range summary")
        ranges[name] = {
            "n": len(sample),
            "median_low": median(float(a) for a, _ in sample),
            "median_high": median(float(b) for _, b in sample),
        }
    return {
        "cohorts": cohorts,
        "growth": round(100 * (c["n"] - f["n"]) / f["n"], 1),
        "base_employers": len({e for e, _ in bases}),
        "salary": q["salary"],
        "ranges": ranges,
        "federal": evaluations(f["hash"]),
    }


def tables(data: Row) -> str:
    groups = data["cohorts"]
    lines = [
        "# Phase 11.5 observed distributions",
        "",
        "[Interpretation and suppression rules](final-research-conclusion.md). Each cell uses its column total. Empty categories are observed zeros. Unknown means missing. Employer labels are source-specific. Private industry groups are analyst assigned. The federal sector label is not an industry classification.",
        "",
    ]
    for g in groups:
        lines.append(
            f"- {g['version']} · {g['n']} ads · {g['employers']} employer labels · {g['jurisdictions']} observed jurisdictions · posted {g['first']} through {g['last']}"
        )
    for field in [
        "sector",
        "coverage",
        "source",
        "role",
        "state",
        "industry",
        "provenance",
        "arrangement",
        "seniority",
        "collected",
    ]:
        lines.extend(
            [
                "",
                f"## {field.title()}",
                "",
                "| Category | Federal | Private | Combined |",
                "|---|---:|---:|---:|",
            ]
        )
        for label in dict.fromkeys(k for g in groups for k in g[field]):
            cells = [
                f"{g[field].get(label, 0)}/{g['n']} ({100 * g[field].get(label, 0) / g['n']:.1f}%)"
                for g in groups
            ]
            lines.append("| " + " | ".join([label, *cells]) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    data = audit()
    check = parser.parse_args().check
    for name, body in [
        ("research-audit.json", json.dumps(data, indent=2, ensure_ascii=False) + "\n"),
        ("research-distributions.md", tables(data)),
    ]:
        path = DOC / name
        if check:
            require(path.read_text(encoding="utf8") == body, f"{name} drift")
        else:
            path.write_text(body, encoding="utf8")
    print(data["federal"], data["ranges"])


if __name__ == "__main__":
    main()
