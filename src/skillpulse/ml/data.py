"""Build a fixed, allow-listed prediction frame and purge related future ads."""

import math
import re
from typing import Any

import pandas as pd
from sqlalchemy import Engine, select

from skillpulse.analytics.cohort import clean, cohort
from skillpulse.ingestion.store import batches, records
from skillpulse.nlp.engine import Rules

type Row = dict[str, Any]
DATASET = "federal-1560-2024-25"
SKILLS = (
    "Python",
    "SQL",
    "R",
    "Machine learning",
    "Data visualization",
    "Tableau",
    "SAS",
    "Natural language processing",
    "AWS",
    "Spark",
    "Statistics",
    "Regression",
)
CATS = [
    "occupation",
    "state",
    "region",
    "seniority",
    "arrangement",
    "experience",
    "quarter",
]
FEATURES = CATS + ["degree", *SKILLS]
REGIONS = {
    "Northeast": "CT ME MA NH RI VT NJ NY PA",
    "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
    "South": "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX",
    "West": "AZ CO ID NM MT UT NV WY AK CA HI OR WA",
}
PAY = re.compile(
    r"\$|\b(?:usd|compensation|salar\w*|pay\w*|bonus|wages?|remuneration|grade|gs[- ]?\d+|\d{2,3}k)\b|\d{2,3},?\d{3}",
    re.IGNORECASE,
)


def safe_text(text: str) -> str:
    return ". ".join(s for s in re.split(r"[.!?;\n]", clean(text)) if not PAY.search(s))


def features(
    occupation: str,
    state: str,
    seniority: str,
    arrangement: str,
    experience: str,
    quarter: int,
    degree: bool,
    skills: set[str],
) -> Row:
    region = next(
        (r for r, states in REGIONS.items() if state in states.split()), "Unknown"
    )
    return dict(
        occupation=occupation,
        state=state,
        region=region,
        seniority=seniority,
        arrangement=arrangement,
        experience=experience,
        quarter=str(quarter),
        degree=int(degree),
        **{s: int(s in skills) for s in SKILLS},
    )


def eligible(pay: Row, target: str) -> bool:
    if target not in {"base", "proxy"} or pay["basis"] != (
        "base" if target == "base" else "unknown"
    ):
        return False
    if (pay["unit"], pay["currency"], pay["source"]) != ("year", "USD", "employer"):
        return False
    lo, hi = pay["annual_min_usd"], pay["annual_max_usd"]
    return bool(lo and hi and 0 < float(lo) <= float(hi) and math.isfinite(float(hi)))


def load(engine: Engine, dataset: str, target: str) -> tuple[pd.DataFrame, Row]:
    jobs, meta = cohort(engine, dataset=dataset)
    with engine.connect() as c:
        raw = {
            f"{r.source}/{r.external_id}": r.payload
            for r in c.execute(
                select(batches.c.source, records.c.external_id, records.c.payload)
                .join(records)
                .where(
                    batches.c.dataset == dataset,
                    batches.c.synthetic.is_(False),
                    records.c.status == "accepted",
                    records.c.verified.is_(True),
                )
            )
        }
    accepted = [j for j in jobs if eligible(raw[j.key]["salary"], target)]
    if not accepted:
        raise ValueError(
            f"No eligible {target} annual USD ranges among {len(jobs)} screened ads"
        )
    rules = Rules()
    rows = []
    for j in accepted:
        source = raw[j.key]["input"]
        if not j.text:
            raise ValueError("Prepare posting text before training")
        text = safe_text(j.text)
        tags = rules.extract(text)
        row = features(
            j.role,
            j.state,
            j.seniority,
            j.arrangement,
            j.experience_band,
            (j.posted.month - 1) // 3 + 1,
            any(t.kind == "education" for t in tags),
            {t.value for t in tags if t.kind == "skill"},
        )
        employer = j.employer.casefold().strip()
        links: list[tuple[str, ...]] = [
            ("site", employer, j.city.casefold(), j.state, j.role)
        ]
        if source.get("requisition"):
            links.append(("req", employer, source["requisition"].strip().casefold()))
        if len(text) > 100:
            links.append(("text", re.sub(r"\d+", "#", text.casefold())))
        rows.append(
            {**row, "posted": j.posted.isoformat(), "links": links, "y": j.midpoint}
        )
    return pd.DataFrame(rows).sort_values("posted", kind="stable").reset_index(
        drop=True
    ), meta


def supported(bundle: Row, row: Row) -> bool:
    return bool(
        bundle["pairs"].get((row["occupation"], row["state"]), 0) >= 5
        and all(bundle["support"][k].get(v, 0) >= 5 for k, v in row.items())
    )


def split(df: pd.DataFrame, cuts: list[str]) -> list[pd.DataFrame]:
    """Purge later occurrences, including links through previously purged ads."""
    seen: set[tuple[str, ...]] = set()
    parts = []
    for start, end in zip(["", *cuts], [*cuts, "9999"], strict=True):
        block = df[(df.posted >= start) & (df.posted < end)]
        keep = block.links.map(lambda links: seen.isdisjoint(links))
        parts.append(block.loc[keep.astype(bool)].copy())
        seen.update(link for links in block.links for link in links)
    return parts
