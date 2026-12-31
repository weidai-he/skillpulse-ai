"""One posting per analytic unit, before any user filters."""

import html
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from sqlalchemy import Engine, select

from skillpulse.db import schema as s
from skillpulse.db.seed import DATASET
from skillpulse.ingestion.pipeline import digest
from skillpulse.ingestion.store import batches, records
from skillpulse.nlp.store import documents, mentions, runs

VERSION = "v1.2/spacy-3.8.21"
UNKNOWN = "Unknown"
type Row = dict[str, Any]
type Mode = Literal["research", "demo"]


@dataclass
class Job:
    key: str
    role: str
    state: str
    posted: date
    source: str
    arrangement: str = UNKNOWN
    metro: str = UNKNOWN
    seniority: str = UNKNOWN
    employer: str = ""
    city: str = ""
    text: str = ""
    low: float | None = None
    high: float | None = None
    extracted: bool = False
    skills: dict[str, set[str]] = field(default_factory=dict)
    education: set[str] = field(default_factory=set)
    experience: set[str] = field(default_factory=set)
    title: str = ""
    years: float | None = None
    sector: str = UNKNOWN
    industry: str = UNKNOWN
    provenance: str = UNKNOWN
    collected: str = UNKNOWN
    link: str | None = None

    @property
    def experience_band(self) -> str:
        if self.years is None:
            return UNKNOWN
        if self.years < 2:
            return "Under 2 years"
        return "2 to under 5 years" if self.years < 5 else "5 years or more"

    @property
    def midpoint(self) -> float | None:
        if self.low is None or self.high is None:
            return None
        return (self.low + self.high) / 2


def level(title: str) -> str:
    match = re.search(
        r"\b(entry[- ]level|intern|junior|jr|mid[- ]level|senior|sr|lead|principal|staff)\b",
        title,
        re.IGNORECASE,
    )
    if not match:
        return UNKNOWN
    label = match[0].lower().replace("-", " ")
    return {"jr": "junior", "sr": "senior"}.get(label, label)


def degree(value: str) -> str:
    v = value.lower().replace(".", "")
    for label, starts in {
        "Bachelor": ("bachelor", "bs"),
        "Master": ("master", "ms", "mba"),
        "Doctorate": ("phd", "doctor"),
        "Associate": ("associate",),
    }.items():
        if v.startswith(starts):
            return label
    return "Other"


def duration(value: str) -> str:
    first = value.lower().split()[0]
    words = [
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ]
    return (str(words.index(first)) if first in words else first) + " yr"


def clean(text: str) -> str:
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", text)).split())


def research(engine: Engine, dataset: str) -> tuple[list[Job], Row]:
    allowed = {"usajobs"} | {
        x.strip()
        for x in os.getenv("SKILLPULSE_RESEARCH_SOURCES", "").split(",")
        if x.strip().startswith("file:")
    }
    with engine.connect() as c:
        scope = c.execute(
            select(batches)
            .where(
                batches.c.synthetic.is_(False),
                batches.c.source.in_(allowed),
                batches.c.dataset == dataset,
            )
            .order_by(batches.c.id)
        ).all()
        if not scope:
            raise LookupError("No approved research dataset")
        if any(r.status != "complete" or r.parameters.get("reference") for r in scope):
            raise ValueError("Incomplete research intake")
        sources = {r.id: r.source for r in scope}
        provenance = [
            {
                "source": r.source,
                "snapshot": r.snapshot,
                "collected": str(r.updated),
                "parameters_hash": digest(r.parameters),
            }
            for r in scope
        ]
        base = (
            select(records)
            .where(
                records.c.batch_id.in_(sources.keys()),
                records.c.status == "accepted",
                records.c.verified.is_(True),
                records.c.duplicate_of.is_(None),
            )
            .order_by(records.c.posted_on, records.c.id)
        )
        jobs = {}
        for r in c.execute(base):
            raw = r.payload["input"]
            loc = r.payload["location"]
            state = loc.get("state")
            mode = loc.get("mode", "unknown")
            if (
                raw.get("is_synthetic")
                or loc.get("country") != "US"
                or not r.role
                or not r.posted_on
            ):
                continue
            if mode == "remote" and raw.get("remote_us") is not True:
                continue
            if state not in s.STATES and not (state is None and mode == "remote"):
                continue
            pay = r.payload["salary"]
            job = Job(
                f"{sources[r.batch_id]}/{r.external_id}",
                r.role,
                state or UNKNOWN,
                r.posted_on,
                sources[r.batch_id],
                arrangement=UNKNOWN if mode == "unknown" else mode,
                metro=loc.get("msa") or UNKNOWN,
                seniority=level(raw["title"]),
                employer=raw["company"],
                city=loc.get("city") or "",
                years=raw.get("experience_years"),
                title=raw["title"],
                sector="Federal" if sources[r.batch_id] == "usajobs" else UNKNOWN,
                industry="Federal government"
                if sources[r.batch_id] == "usajobs"
                else UNKNOWN,
                collected=r.collected.date().isoformat(),
                provenance="Employer" if pay.get("annual_min_usd") else "Missing",
            )
            if (
                raw.get("salary_source") == "employer"
                and raw.get("currency", "").upper() == "USD"
                and raw.get("basis") != "total"
            ):
                for attr in ("min", "max"):
                    amount = pay.get(f"annual_{attr}_usd")
                    if amount is not None:
                        setattr(job, "low" if attr == "min" else "high", float(amount))
            jobs[r.id] = job
        # Keep only the latest document and its pinned run. Missing NLP stays missing.
        latest = {}
        for d in c.execute(
            select(documents)
            .where(documents.c.observation_id.in_(jobs.keys()))
            .order_by(documents.c.id)
        ):
            jobs[d.observation_id].text = d.body
            latest[d.observation_id] = d.id
        selected = {doc: jobs[i] for i, doc in latest.items()}
        q = (
            select(
                runs.c.document_id,
                mentions.c.kind,
                mentions.c.value,
                mentions.c.priority,
            )
            .select_from(runs.outerjoin(mentions))
            .where(
                runs.c.document_id.in_(selected.keys()),
                runs.c.status == "complete",
                runs.c.method == "rules",
                runs.c.version == VERSION,
            )
        )
        for m in c.execute(q):
            job = selected[m.document_id]
            job.extracted = True
            if m.kind == "skill":
                job.skills.setdefault(m.value, set()).add(m.priority)
            elif m.kind == "education":
                job.education.add(degree(m.value))
            elif m.kind == "experience":
                job.experience.add(duration(m.value))
    return list(jobs.values()), {"batches": provenance, "extractor": VERSION}


def demo(engine: Engine) -> tuple[list[Job], Row]:
    j = s.jobs.c
    stmt = (
        select(
            j.id,
            j.external_id,
            j.posted_on,
            j.is_remote,
            s.occupations.c.name,
            s.locations.c.state,
            s.salaries.c.annual_usd,
            s.skills.c.name.label("skill"),
            s.companies.c.name.label("company"),
        )
        .select_from(
            s.jobs.join(s.runs)
            .join(s.datasets)
            .join(s.occupations)
            .join(s.locations)
            .join(s.companies)
            .outerjoin(s.salaries)
            .outerjoin(s.links)
            .outerjoin(s.skills)
        )
        .where(
            s.datasets.c.identifier == DATASET,
            s.datasets.c.is_synthetic.is_(True),
            j.geo_verified.is_(True),
        )
        .order_by(j.id)
    )
    jobs: dict[int, Job] = {}
    with engine.connect() as c:
        for r in c.execute(stmt):
            if r.id not in jobs:
                jobs[r.id] = Job(
                    r.external_id,
                    r.name,
                    r.state,
                    r.posted_on,
                    "synthetic generator",
                    employer=r.company,
                    arrangement="remote" if r.is_remote else UNKNOWN,
                    low=r.annual_usd,
                    high=r.annual_usd,
                    extracted=True,
                )
            if r.skill:
                jobs[r.id].skills[r.skill] = {"unspecified"}
    return list(jobs.values()), {"extractor": "assigned synthetic tags", "batches": []}


def unique(rows: list[Job], threshold: float = 0.80) -> list[Job]:
    """Keep the earliest source ID or near-identical ad within a narrow block."""
    blocks: dict[tuple[str, ...], list[tuple[date, set[tuple[str, ...]]]]] = (
        defaultdict(list)
    )
    seen = set()
    result = []
    for job in rows:
        if job.key in seen:
            continue
        seen.add(job.key)
        if job.text and job.employer and job.midpoint is not None:
            key = (
                job.employer.casefold(),
                job.city,
                job.state,
                job.role,
                str(job.low),
                str(job.high),
                job.arrangement,
            )
            tokens = re.findall(r"\w+", clean(job.text).casefold())
            grams = {tuple(tokens[i : i + 5]) for i in range(len(tokens) - 4)}
            if len(grams) >= 40:
                if any(
                    abs((job.posted - d).days) <= 7
                    and len(grams & g) / len(grams | g) >= threshold
                    for d, g in blocks[key]
                ):
                    continue
                blocks[key].append((job.posted, grams))
        result.append(job)
    return result


def expanded(engine: Engine, dataset: str) -> tuple[list[Job], Row]:
    from skillpulse.ingestion.private import (
        FED,
        fingerprint,
        ledger,
        published,
        salary_info,
    )

    private = dataset.replace("combined-", "private-", 1)
    expected = published(engine).get(private)
    if not expected:
        raise LookupError("Unreviewed release")
    records_private = ledger(engine, private)
    if fingerprint(records_private) != expected:
        raise ValueError("Changed private release")
    rows: list[Job] = []
    meta: Row = {"batches": [], "extractor": "No private text retained"}
    if dataset != private:
        rows, meta = cohort(engine, dataset=FED)
        if (
            meta["snapshot"]
            != "6798528bcfd50cf59135532226a3d7c6816bb9ba10aaca4b27601fc6759f2f90"
        ):
            raise ValueError("Federal baseline differs from reviewed version")
        meta = {**meta, "federal_snapshot": meta["snapshot"]}
    seen = set()
    for row in records_private:
        if row.source not in seen:
            meta["batches"].append(
                {
                    "source": row.source,
                    "snapshot": row.snapshot,
                    "collected": str(row.collected),
                    "parameters_hash": expected,
                }
            )
            seen.add(row.source)
        if row.status != "accepted" or not row.verified or row.duplicate_of is not None:
            continue
        raw = row.payload["input"]
        loc = row.payload["location"]
        if (
            raw["is_synthetic"] is not False
            or loc["country"] != "US"
            or not row.posted_on
            or (loc["mode"] == "remote" and not raw["remote_us"])
        ):
            raise ValueError("Invalid release")
        provenance, parts = salary_info(row)
        job = Job(
            f"{row.source}/{row.payload['board']}/{row.external_id}",
            row.role,
            loc.get("state") or UNKNOWN,
            row.posted_on,
            row.source,
            arrangement=loc["mode"] if loc["mode"] != "unknown" else UNKNOWN,
            seniority=level(raw["title"]),
            employer=raw["company"],
            title=raw["title"],
            industry=row.payload["industry"],
            sector="Private",
            provenance=provenance,
            collected=row.collected.date().isoformat(),
            link=raw["url"],
            city=loc.get("city") or "",
        )
        if len(parts) == 1 and parts[0].get("basis") != "total":
            a, z = parts[0].get("annual_min_usd"), parts[0].get("annual_max_usd")
            if a and z:
                job.low, job.high = float(a), float(z)
        rows.append(job)
    return rows, {**meta, "private_hash": expected}


def cohort(
    engine: Engine, mode: Mode = "research", dataset: str = "federal-jan24"
) -> tuple[list[Job], Row]:
    if mode == "demo":
        rows, meta = demo(engine)
        dataset = DATASET
    elif dataset.startswith(("combined-v1-", "private-v1-")):
        rows, meta = expanded(engine, dataset)
    else:
        rows, meta = research(engine, dataset)
    retained = rows if "private_hash" in meta else unique(rows)
    fingerprints = [
        digest(
            [
                j.key,
                j.posted,
                j.role,
                j.state,
                j.metro,
                j.arrangement,
                j.seniority,
                j.years,
                j.low,
                j.high,
                j.extracted,
                digest(j.text),
                {k: sorted(v) for k, v in j.skills.items()},
                sorted(j.education),
                sorted(j.experience),
            ]
        )
        for j in retained
    ]
    return retained, {
        **meta,
        "dataset": dataset,
        "mode": mode,
        "is_synthetic": mode == "demo",
        "before_overlap_check": len(rows),
        "retained": len(retained),
        "snapshot": digest([dataset, mode, meta, sorted(fingerprints)]),
    }


def filtered(
    rows: list[Job],
    occupation: str | None = None,
    state: str | None = None,
    seniority: str | None = None,
    start: date | None = None,
    end: date | None = None,
    arrangement: str | None = None,
) -> list[Job]:
    return [
        j
        for j in rows
        if (occupation is None or occupation == j.role)
        and (state is None or state == j.state)
        and (seniority is None or seniority == j.seniority)
        and (start is None or j.posted >= start)
        and (end is None or j.posted <= end)
        and (arrangement is None or arrangement == j.arrangement)
    ]
