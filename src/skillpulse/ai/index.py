"""Publish one verified cohort atomically. No user input can be indexed."""

from typing import Any

import sqlalchemy as sa

from skillpulse.ai.encoder import VERSION, encode
from skillpulse.ai.store import docs, tags
from skillpulse.analytics.cohort import clean, cohort
from skillpulse.db.connection import connect
from skillpulse.ingestion.pipeline import digest
from skillpulse.nlp.taxonomy import ALIASES, CATEGORIES

DATASET = "federal-1560-2024-25"
type Row = dict[str, Any]


def build(source: sa.Engine, target: sa.Engine) -> Row:
    jobs, meta = cohort(source, dataset=DATASET)
    if (
        not jobs
        or meta["is_synthetic"]
        or any(
            not j.key.startswith("usajobs/")
            or not j.extracted
            or not j.text
            or j.posted.year not in (2024, 2025)
            for j in jobs
        )
    ):
        raise ValueError("Expected verified USAJOBS cohort with complete extraction")
    rows: list[Row] = []
    links: list[Row] = []
    for j in jobs:
        rows.append(
            {
                "key": j.key,
                "kind": "job",
                "body": j.role + ". " + clean(j.text),
                "state": j.state,
                "occupation": j.role,
                "seniority": j.seniority,
                "arrangement": j.arrangement,
                "posted": j.posted,
                "salary": j.midpoint,
                "experience": sorted(j.experience),
            }
        )
        links.extend(
            {"doc": j.key, "skill": s, "priority": p}
            for s, ps in j.skills.items()
            for p in ps
        )
    for skill, group in CATEGORIES.items():
        aliases = ", ".join(a for a, k in ALIASES.items() if k == skill)
        rows.append(
            {
                "key": "skill/" + skill,
                "kind": "skill",
                "body": f"{skill}. {group}. {aliases}",
            }
        )
    with target.connect() as c:
        cached = {
            r.key: r.digest for r in c.execute(sa.select(docs.c.key, docs.c.digest))
        }
    pending = []
    for r in rows:
        r.update(
            snapshot=meta["snapshot"],
            version=VERSION,
            digest=digest([VERSION, r["body"]]),
        )
        if cached.get(r["key"]) != r["digest"]:
            pending.append(r)
    for start in range(0, len(pending), 24):
        batch = pending[start : start + 24]
        for r, v in zip(batch, encode([item["body"] for item in batch]), strict=True):
            r["embedding"] = v
    with target.begin() as c:
        c.execute(tags.delete())
        c.execute(docs.delete().where(docs.c.key.not_in([r["key"] for r in rows])))
        for r in rows:
            if r["key"] in cached:
                c.execute(
                    docs.update()
                    .where(docs.c.key == r["key"])
                    .values(**r, updated=sa.func.now())
                )
            else:
                c.execute(docs.insert().values(**r))
        if links:
            c.execute(tags.insert(), links)
        if target.dialect.name == "sqlite":
            c.exec_driver_sql("DELETE FROM career_fts")
            c.exec_driver_sql(
                "INSERT INTO career_fts SELECT key,body FROM career_documents WHERE kind='job'"
            )
    return {
        "jobs": len(jobs),
        "skills": len(CATEGORIES),
        "encoded": len(pending),
        "snapshot": meta["snapshot"],
        "version": VERSION,
    }


if __name__ == "__main__":
    engine = connect()
    print(build(engine, engine))
