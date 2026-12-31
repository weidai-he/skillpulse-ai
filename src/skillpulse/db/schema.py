"""SQLAlchemy Core schema. Dataset origin is inherited through foreign keys."""

import sqlalchemy as sa

STATES = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
]
metadata = sa.MetaData()


def pk() -> sa.Column[int]:
    return sa.Column("id", sa.Integer, primary_key=True)


def label(name: str = "name") -> sa.Column[str]:
    return sa.Column(name, sa.String(200), nullable=False, unique=True)


def ref(name: str, table: str) -> sa.Column[int]:
    return sa.Column(
        name, sa.Integer, sa.ForeignKey(table + ".id"), nullable=False, index=True
    )


def dimension(name: str) -> sa.Table:
    return sa.Table(name, metadata, pk(), label())


sources = sa.Table("data_sources", metadata, pk(), label(), label("source_key"))
datasets = sa.Table(
    "datasets",
    metadata,
    pk(),
    label("identifier"),
    sa.Column("is_synthetic", sa.Boolean, nullable=False),
)
runs = sa.Table(
    "ingestion_runs",
    metadata,
    pk(),
    ref("dataset_id", "datasets"),
    ref("source_id", "data_sources"),
    sa.Column(
        "ingested_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.UniqueConstraint("id", "source_id"),
)
companies = dimension("companies")
occupations = dimension("occupations")
skills = dimension("skills")
aliases = sa.Table(
    "skill_aliases", metadata, pk(), label("alias"), ref("skill_id", "skills")
)
locations = sa.Table(
    "us_locations",
    metadata,
    pk(),
    label("state"),
    sa.CheckConstraint(sa.column("state").in_(STATES), name="us_state"),
)
jobs = sa.Table(
    "job_postings",
    metadata,
    pk(),
    sa.Column("run_id", sa.Integer, nullable=False, index=True),
    sa.Column("source_id", sa.Integer, nullable=False),
    sa.ForeignKeyConstraint(
        ["run_id", "source_id"], ["ingestion_runs.id", "ingestion_runs.source_id"]
    ),
    sa.Column("external_id", sa.String(200), nullable=False),
    sa.UniqueConstraint("source_id", "external_id"),
    ref("company_id", "companies"),
    ref("location_id", "us_locations"),
    ref("occupation_id", "occupations"),
    sa.Column("posted_on", sa.Date, nullable=False, index=True),
    sa.Column("geo_verified", sa.Boolean, nullable=False),
    sa.Column("is_remote", sa.Boolean, nullable=False),
)
links = sa.Table(
    "job_skills",
    metadata,
    ref("job_id", "job_postings"),
    ref("skill_id", "skills"),
    sa.PrimaryKeyConstraint("job_id", "skill_id"),
)
salaries = sa.Table(
    "salary_observations",
    metadata,
    pk(),
    ref("job_id", "job_postings"),
    sa.UniqueConstraint("job_id"),
    sa.Column("annual_usd", sa.Integer, nullable=False, index=True),
    sa.CheckConstraint("annual_usd > 0", name="positive_pay"),
)
