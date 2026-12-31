"""Versioned inputs, extraction runs and evidence."""

import sqlalchemy as sa

from skillpulse.ingestion.store import metadata, records

__all__ = ["documents", "mentions", "metadata", "runs"]
documents = sa.Table(
    "requirement_documents",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column(
        "observation_id", sa.ForeignKey(records.c.id), nullable=False, index=True
    ),
    sa.Column("digest", sa.String(64), nullable=False),
    sa.Column("body", sa.Text, nullable=False),
    sa.Column(
        "retrieved_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.UniqueConstraint("observation_id", "digest"),
)

runs = sa.Table(
    "requirement_runs",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("document_id", sa.ForeignKey(documents.c.id), nullable=False, index=True),
    sa.Column("method", sa.String(24), nullable=False),
    sa.Column("version", sa.String(250), nullable=False),
    sa.Column("status", sa.String(24), nullable=False),
    sa.Column("elapsed_ms", sa.Float, nullable=False),
    sa.Column("cost_usd", sa.Numeric(18, 10)),
    sa.Column("usage", sa.JSON, nullable=False),
    sa.Column("error", sa.String(120)),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    ),
    sa.UniqueConstraint("document_id", "method", "version"),
)

mentions = sa.Table(
    "requirement_mentions",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("run_id", sa.ForeignKey(runs.c.id), nullable=False, index=True),
    sa.Column("kind", sa.String(24), nullable=False),
    sa.Column("value", sa.Text, nullable=False),
    sa.Column("category", sa.String(64)),
    sa.Column("priority", sa.String(20), nullable=False),
    sa.Column("start", sa.Integer, nullable=False),
    sa.Column("end", sa.Integer, nullable=False),
    sa.Column("quote", sa.Text, nullable=False),
    sa.Column("confidence", sa.Float),
    sa.CheckConstraint('start >= 0 AND "end" > start', name="positive_span"),
    sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
)
