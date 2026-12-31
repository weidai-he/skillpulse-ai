"""Versioned job and skill embeddings and lexical index."""

from alembic import op

from skillpulse.ai.store import docs, tags

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    docs.create(bind)
    tags.create(bind)
    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX career_fts ON career_documents USING gin (to_tsvector('english', body))"
        )
    else:
        op.execute("CREATE VIRTUAL TABLE career_fts USING fts5(key UNINDEXED,body)")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute("DROP TABLE career_fts")
    tags.drop(bind)
    docs.drop(bind)
