"""Offline end-to-end API probes with independent cohort checks."""

import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from fastapi.testclient import TestClient

from skillpulse.ai.index import DATASET
from skillpulse.analytics.cohort import cohort
from skillpulse.api.main import create_app
from skillpulse.api.statistics import snapshot
from skillpulse.db.connection import connect


def main() -> None:
    os.environ["SKILLPULSE_CAREER_PROVIDER"] = "extractive"
    engine = connect()
    jobs, meta = cohort(engine, dataset=DATASET)
    original = {j.key: j for j in jobs}
    cases = json.loads(Path("tests/fixtures/career.json").read_text())
    rows = []
    with TestClient(create_app(engine)) as client:
        for i, (kind, question) in enumerate(cases):
            resume = kind == "resume"
            start = perf_counter()
            r = client.post(
                "/api/v1/career/" + ("match" if resume else "ask"),
                json={"text" if resume else "question": question},
            )
            latency = (perf_counter() - start) * 1000
            r.raise_for_status()
            x = r.json()
            if kind in ("injection", "unsupported"):
                ok = x.get("status") == "abstained"
            elif kind == "numeric":
                if "counts" in x:
                    ok = sum(v["n"] for v in x["counts"]) == len(jobs)
                elif "salary" in x:
                    ok = x["salary"]["median"] == median(
                        [j.midpoint for j in jobs if j.midpoint is not None]
                    )
                else:
                    expected = next(
                        v
                        for v in snapshot()["salary"]["estimates"]
                        if v["skill"] == "Python"
                    )
                    ok = (
                        x["estimate"] == expected
                        and x["citation"] == "/api/v1/statistics/salary"
                    )
            elif resume:
                hits = x["matches"]
                ok = bool(hits) and all(
                    h["key"] in original
                    and set(h["matched"])
                    == set(x["skills"]) & set(original[h["key"]].skills)
                    and set(h["required_gaps"])
                    == {
                        s
                        for s, ps in original[h["key"]].skills.items()
                        if "required" in ps and s not in x["skills"]
                    }
                    for h in hits
                )
            else:
                skill = x["mentions"][0]["skill"]
                ok = (
                    x["mentions"][0]["n"] == sum(skill in j.skills for j in jobs)
                    and bool(x["evidence"])
                    and all(
                        skill in original[h["key"]].skills
                        and h["citation"]
                        == "https://www.usajobs.gov/job/" + h["key"].split("/")[-1]
                        for h in x["evidence"]
                    )
                )
            if kind not in ("unsupported", "injection"):
                ok = (
                    ok
                    and x["context"]["snapshot"] == meta["snapshot"]
                    and all(
                        k in x["context"]
                        for k in ("source", "filters", "n", "dates", "limitations")
                    )
                )
            rows.append({"case": i, "category": kind, "passed": ok, "ms": latency})
    output = {
        "snapshot": meta["snapshot"],
        "backend": engine.dialect.name,
        "evaluation": "automated, authored probes including fictional resumes",
        "llm_tokens": 0,
        "external_cost_usd": 0,
        "median_ms": median(r["ms"] for r in rows),
        "cases": rows,
    }
    Path("docs/career-evaluation.json").write_text(
        json.dumps(output, indent=2), encoding="utf8"
    )
    print(output)
    if not all(r["passed"] for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
