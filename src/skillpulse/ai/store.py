"""Search projection. Only the offline indexer writes to these tables."""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from skillpulse.nlp.store import metadata

__all__ = ["docs", "metadata", "tags"]
docs = sa.Table(
    "career_documents",
    metadata,
    sa.Column("key", sa.String(160), primary_key=True),
    sa.Column("kind", sa.String(8), nullable=False),
    sa.Column("snapshot", sa.String(64), nullable=False),
    sa.Column("version", sa.String(160), nullable=False),
    sa.Column("digest", sa.String(64), nullable=False),
    sa.Column("body", sa.Text, nullable=False),
    sa.Column(
        "embedding", Vector(384).with_variant(sa.JSON(), "sqlite"), nullable=False
    ),
    sa.Column("state", sa.String(16)),
    sa.Column("occupation", sa.String(64)),
    sa.Column("seniority", sa.String(32)),
    sa.Column("arrangement", sa.String(24)),
    sa.Column("posted", sa.Date),
    sa.Column("salary", sa.Float),
    sa.Column("experience", sa.JSON),
    sa.Column(
        "updated",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.CheckConstraint("kind in ('job','skill')"),
)
tags = sa.Table(
    "career_tags",
    metadata,
    sa.Column("doc", sa.ForeignKey(docs.c.key, ondelete="CASCADE"), primary_key=True),
    sa.Column("skill", sa.String(100), primary_key=True),
    sa.Column("priority", sa.String(24), primary_key=True),
)
sa.Index("career_lookup", docs.c.kind, docs.c.state, docs.c.occupation, docs.c.posted)
sa.Index("career_skill", tags.c.skill, tags.c.doc)
