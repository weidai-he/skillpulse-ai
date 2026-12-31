"""Build aggregate-only results for the fixed public series."""

import os
from calendar import monthrange
from collections import Counter
from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import Engine, select

from skillpulse.analytics.cohort import Job, clean, cohort, research
from skillpulse.analytics.metrics import share
from skillpulse.ingestion.benchmarks import CPI
from skillpulse.ingestion.pipeline import report
from skillpulse.ingestion.store import batches, records, references
from skillpulse.nlp.taxonomy import CATEGORIES
from skillpulse.statistics.models import Row, fit

DATASET = "federal-1560-2024-25"
BASE = "2024-01"
SKILLS = [
    "Python",
    "SQL",
    "AWS",
    "Azure",
    "Google Cloud",
    "PyTorch",
    "TensorFlow",
    "Spark",
    "Docker",
    "Kubernetes",
    "LLM engineering",
    "RAG",
    "Statistical modeling",
    "R",
    "Machine learning",
    "Tableau",
    "Data visualization",
    "Natural language processing",
    "SAS",
    "Excel",
]


def expand(names: set[str]) -> set[str]:
    if any(CATEGORIES.get(k) == "LLM engineering" for k in names):
        names.add("LLM engineering")
    if "Retrieval-augmented generation" in names:
        names.add("RAG")
    if names & {
        "Regression",
        "Bayesian inference",
        "Experimental design",
        "Hypothesis testing",
    }:
        names.add("Statistical modeling")
    return names


def frame(jobs: list[Job]) -> pd.DataFrame:
    rows: list[Row] = []
    for j in jobs:
        names = expand(set(j.skills))
        words = len(clean(j.text).split())
        rows.append(
            {
                "source": j.source,
                "role": j.role,
                "state": j.state,
                "region": j.state if j.state in {"DC", "MD", "VA"} else "Other",
                "seniority": j.seniority,
                "mode": j.arrangement,
                "employer": j.employer,
                "degree": bool(j.education),
                "duration": bool(j.experience),
                "structured_years": j.years,
                "words": words,
                "log_words": np.log(max(1, words)),
                "year": j.posted.year,
                "month": j.posted.strftime("%Y-%m"),
                "half": f"{j.posted.year}-H{1 if j.posted.month <= 6 else 2}",
                "mid": j.midpoint,
                "low": j.low,
                "high": j.high,
                "extracted": j.extracted,
                "required": sum("required" in p for p in j.skills.values()),
                **{k: int(k in names) for k in SKILLS},
            }
        )
        rows[-1]["required_tags"] = expand(
            {k for k, v in j.skills.items() if "required" in v}
        )
    return pd.DataFrame(rows)


def disclosure(df: pd.DataFrame) -> Row:
    out = {}
    for key in ("role", "source", "year", "state", "seniority", "mode", "region"):
        out[key] = [
            {
                "label": str(label),
                "usable": share(int(g.mid.notna().sum()), len(g)),
                "missing": int(g.mid.isna().sum()),
            }
            for label, g in df.groupby(key)
            if len(g) >= 5
        ]
    return {"usable": share(int(df.mid.notna().sum()), len(df)), "by": out}


def trends(df: pd.DataFrame) -> Row:
    x = df.loc[df.extracted].copy()
    annual = []
    for (year, role), g in x.groupby(["year", "role"]):
        if len(g) < 20:
            continue
        annual.append(
            {
                "year": int(year),
                "role": role,
                "n": len(g),
                "mean_required": float(g.required.mean()),
                "median_required": float(g.required.median()),
                "any_required": int((g.required > 0).sum()),
                "median_words": float(g.words.median()),
                "duration_mentions": int(g.duration.sum()),
                "structured_experience": int(g.structured_years.notna().sum()),
                "mentions": {k: int(g[k].sum()) for k in SKILLS},
            }
        )
        annual[-1]["required_by_skill"] = {
            k: sum(k in tags for tags in g.required_tags) for k in SKILLS
        }
    x = x.loc[x.role == "Data Scientist"].copy()
    x["length_band"] = pd.cut(
        x.words, [0, 500, 1000, 1500, np.inf], labels=False, include_lowest=True
    )
    keys = ["source", "role", "seniority", "region", "length_band"]
    matched: Counter[int] = Counter()
    standardized = 0.0
    for _, g in x.groupby(keys):
        a = g[g.year == 2024].required
        b = g[g.year == 2025].required
        if min(len(a), len(b)) >= 5:
            matched.update({2024: len(a), 2025: len(b)})
            standardized += len(g) * float(b.mean() - a.mean())
    support = {
        str(y): share(matched[y], int((x.year == y).sum())) for y in [2024, 2025]
    }
    ok = all(
        v["count"] >= 50 and v["count"] * 2 >= v["denominator"]
        for v in support.values()
    )
    return {
        "annual": annual,
        "matched": support,
        "standardized_difference": standardized / sum(matched.values()) if ok else None,
        "status": "descriptive only" if ok else "insufficient common support",
        "trend_inference": "withheld: unvalidated requirement tags and sparse seniority",
    }


def real_pay(df: pd.DataFrame, index: dict[str, float]) -> Row:
    if BASE not in index or any(v <= 0 or not np.isfinite(v) for v in index.values()):
        raise ValueError("Missing base month or invalid CPI")
    paid = df[df.mid.notna()].copy()
    paid["index_value"] = paid.month.map(index)
    matched = paid.dropna(subset=["index_value"]).copy()
    matched["real"] = matched.mid * index[BASE] / matched.index_value
    result = []
    for year, g in matched.groupby("year"):
        if len(g) >= 20:
            result.append(
                {
                    "year": int(year),
                    "n": len(g),
                    "nominal_median": float(g.mid.median()),
                    "real_median": float(g.real.median()),
                }
            )
    return {
        "series": CPI,
        "base": BASE,
        "base_index": index[BASE],
        "annual": result,
        "excluded": dict(Counter(paid.loc[paid.index_value.isna(), "month"])),
    }


def run(engine: Engine) -> Row:
    vintage = os.getenv("SKILLPULSE_CPI_SNAPSHOT", "2026-12-29")
    cpi_snapshot = date.fromisoformat(vintage).isoformat()
    jobs, meta = cohort(engine, dataset=DATASET)
    if len(meta["batches"]) != 8 or {b["source"] for b in meta["batches"]} != {
        "usajobs"
    }:
        raise ValueError("Expected the eight complete public series windows")
    with engine.connect() as c:
        expected = {
            (
                date(y, m, 1).isoformat(),
                date(y, m + 2, monthrange(y, m + 2)[1]).isoformat(),
                "1560",
            )
            for y in (2024, 2025)
            for m in (1, 4, 7, 10)
        }
        params = c.scalars(
            select(batches.c.parameters).where(
                batches.c.dataset == DATASET,
                batches.c.source == "usajobs",
                batches.c.synthetic.is_(False),
            )
        )
        if {(r["start"], r["end"], r["series"]) for r in params} != expected or any(
            j.posted.year not in (2024, 2025) for j in jobs
        ):
            raise ValueError("Unexpected series or dates")
        missing_ids = [j.key.split("/", 1)[1] for j in jobs if j.midpoint is None]
        periods = Counter(
            raw["input"].get("period") or "unknown"
            for raw in c.scalars(
                select(records.c.payload)
                .join(batches)
                .where(
                    batches.c.dataset == DATASET,
                    batches.c.source == "usajobs",
                    batches.c.synthetic.is_(False),
                    records.c.status == "accepted",
                    records.c.external_id.in_(missing_ids),
                )
            )
        )
        if sum(periods.values()) != len(missing_ids):
            raise ValueError("Cannot reconcile unavailable pay records")
        index = {
            r.period: float(r.payload["index"])
            for r in c.execute(
                select(references)
                .join(batches)
                .where(
                    batches.c.source == "cpi",
                    batches.c.dataset == "official",
                    batches.c.snapshot == cpi_snapshot,
                    batches.c.status == "complete",
                    batches.c.synthetic.is_(False),
                    references.c.series == CPI,
                )
            )
            if r.payload["index"] is not None
        }
    df = frame(jobs)
    if not df.extracted.all():
        raise ValueError("Complete the pinned extraction before analysis")
    paid = df[(df.role == "Data Scientist") & df.mid.notna()]
    model = fit(paid, SKILLS)
    unfiltered = frame(research(engine, DATASET)[0])
    unscreened = unfiltered[
        (unfiltered.role == "Data Scientist") & unfiltered.mid.notna()
    ]
    return {
        "meta": meta,
        "intake": report(engine, DATASET, False)["statuses"],
        "disclosure": {**disclosure(df), "unusable_periods": dict(periods)},
        "salary": model,
        "before_overlap": fit(unscreened, SKILLS),
        "skills": trends(df),
        "cpi": {**real_pay(df, index), "snapshot": cpi_snapshot},
    }
