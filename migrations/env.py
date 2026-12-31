from alembic import context

from skillpulse.ai.store import metadata
from skillpulse.db.connection import connect

engine = connect()


def include_object(
    obj: object, name: str | None, kind: str, reflected: bool, compare_to: object
) -> bool:
    # The migration owns the FTS5 virtual table and SQLite owns its shadow tables.
    return not (
        engine.dialect.name == "sqlite"
        and reflected
        and kind == "table"
        and name
        in {
            "career_fts",
            "career_fts_config",
            "career_fts_data",
            "career_fts_docsize",
            "career_fts_content",
            "career_fts_idx",
        }
    )


if context.is_offline_mode():
    context.configure(url=engine.url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=metadata,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
