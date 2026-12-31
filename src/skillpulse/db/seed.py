"""Create an isolated, deterministic demonstration dataset in one transaction."""

import json
from datetime import date, timedelta
from random import Random

from sqlalchemy import Column, Connection, select

from skillpulse.db import schema as s
from skillpulse.db.connection import connect

DATASET = "synthetic-us-v1"
ROLES = {
    "Data Scientist": (140, "Python SQL Statistics"),
    "Data Analyst": (90, "SQL Excel Tableau"),
    "Machine Learning Engineer": (165, "Python PyTorch Docker"),
    "AI Engineer": (160, "Python Transformers AWS"),
    "Applied Scientist": (155, "Python Statistics PyTorch"),
    "Data Engineer": (135, "SQL Spark AWS"),
    "Research Scientist": (150, "Python Statistics R"),
    "Business Intelligence Analyst": (98, "SQL Tableau Excel"),
}
SKILLS = sorted(
    {name for _, tools in ROLES.values() for name in tools.split()}
    | {"Azure", "Git", "Kubernetes", "Snowflake"}
)


def seed(c: Connection) -> bool:
    if c.scalar(select(s.datasets.c.id).where(s.datasets.c.identifier == DATASET)):
        return False
    rng = Random(202612)
    dataset = c.scalar(
        s.datasets.insert()
        .values(identifier=DATASET, is_synthetic=True)
        .returning(s.datasets.c.id)
    )
    source = c.scalar(
        s.sources.insert()
        .values(name="Synthetic generator v1", source_key=DATASET)
        .returning(s.sources.c.id)
    )
    run = c.scalar(
        s.runs.insert()
        .values(dataset_id=dataset, source_id=source)
        .returning(s.runs.c.id)
    )

    def dimension(column: Column[str], names: list[str]) -> dict[str, int]:
        table = column.table
        assert table is not None
        ids = {
            str(row[0]): int(row[1]) for row in c.execute(select(column, table.c.id))
        }
        for name in names:
            if name not in ids:
                ids[name] = int(
                    c.execute(
                        table.insert().values({column: name}).returning(table.c.id)
                    ).scalar_one()
                )
        return ids

    states = dimension(s.locations.c.state, s.STATES)
    roles = dimension(s.occupations.c.name, list(ROLES))
    employers = dimension(
        s.companies.c.name, [f"Synthetic Labs {i:03}" for i in range(120)]
    )
    skills = dimension(s.skills.c.name, SKILLS)
    c.execute(
        s.aliases.insert().values(alias="Amazon Web Services", skill_id=skills["AWS"])
    )
    records: list[dict[str, object]] = []
    pay = []
    tags = []
    for state in s.STATES:
        for role, (base, tools) in ROLES.items():
            weight = {
                "CA": 10,
                "NY": 7,
                "TX": 6,
                "WA": 5,
                "MA": 4,
                "IL": 3,
                "FL": 3,
            }.get(state, 1)
            for _ in range(weight * rng.randint(2, 9)):
                records.append(
                    {
                        "run_id": run,
                        "source_id": source,
                        "external_id": f"synthetic-{len(records):06}",
                        "company_id": rng.choice(list(employers.values())),
                        "location_id": states[state],
                        "occupation_id": roles[role],
                        "posted_on": date(2026, 1, 1)
                        + timedelta(days=rng.randrange(365)),
                        "geo_verified": True,
                        "is_remote": rng.random() < 0.29,
                    }
                )
                pay.append(max(50, round(rng.gauss(base, 23))) * 1000)
                tags.append(
                    sorted(set(rng.sample(tools.split(), 2) + rng.sample(SKILLS, 3)))
                )
    ids = list(
        c.scalars(
            s.jobs.insert().returning(s.jobs.c.id, sort_by_parameter_order=True),
            records,
        )
    )
    c.execute(
        s.salaries.insert(),
        [{"job_id": i, "annual_usd": v} for i, v in zip(ids, pay, strict=True)],
    )
    c.execute(
        s.links.insert(),
        [
            {"job_id": i, "skill_id": skills[t]}
            for i, ts in zip(ids, tags, strict=True)
            for t in ts
        ],
    )
    return True


if __name__ == "__main__":
    engine = connect()
    with engine.begin() as conn:
        created = seed(conn)
    engine.dispose()
    print(json.dumps({"dataset": DATASET, "is_synthetic": True, "created": created}))
