"""Audited intake tables, independent of the public demo."""

import sqlalchemy as sa

from skillpulse.db.schema import metadata, pk, ref

__all__ = ["batches", "metadata", "records", "references"]

batches = sa.Table(
    "etl_batches",
    metadata,
    pk(),
    sa.Column("source", sa.String(100), nullable=False),
    sa.Column("dataset", sa.String(120), nullable=False),
    sa.Column("synthetic", sa.Boolean, nullable=False),
    sa.Column("snapshot", sa.String(80), nullable=False),
    sa.Column("parameters", sa.JSON, nullable=False),
    sa.Column("cursor", sa.Text, nullable=False),
    sa.Column("pages", sa.Integer, nullable=False),
    sa.Column("status", sa.String(16), nullable=False),
    sa.Column("error", sa.String(128)),
    sa.Column("updated", sa.DateTime(timezone=True), nullable=False),
    sa.UniqueConstraint("source", "dataset", "synthetic", "snapshot"),
)

records = sa.Table(
    "etl_observations",
    metadata,
    pk(),
    ref("batch_id", "etl_batches"),
    sa.Column("position", sa.Integer, nullable=False),
    sa.Column("collected", sa.DateTime(timezone=True), nullable=False),
    sa.Column("external_id", sa.Text, index=True),
    sa.Column("status", sa.String(32), nullable=False),
    sa.Column("verified", sa.Boolean, nullable=False),
    sa.Column("posted_on", sa.Date),
    sa.Column("role", sa.String(80)),
    sa.Column("block", sa.String(64), index=True),
    sa.Column("duplicate_of", sa.Integer, sa.ForeignKey("etl_observations.id")),
    sa.Column("payload", sa.JSON, nullable=False),
    sa.UniqueConstraint("batch_id", "position"),
)
references = sa.Table(
    "etl_references",
    metadata,
    pk(),
    ref("batch_id", "etl_batches"),
    sa.Column("series", sa.String(128), nullable=False),
    sa.Column("period", sa.String(64), nullable=False),
    sa.Column("payload", sa.JSON, nullable=False),
    sa.UniqueConstraint("batch_id", "series", "period"),
)
