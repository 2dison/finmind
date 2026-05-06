import os
from contextlib import contextmanager
from sqlalchemy import inspect, text
from sqlalchemy import create_engine as sa_create_engine
from sqlalchemy.orm import sessionmaker, Session


def get_engine(db_url: str | None = None):
    url = db_url or os.getenv("DATABASE_URL", "sqlite:///finmind.db")
    return sa_create_engine(url, echo=False)


_SQLITE_AUDIT_COLUMNS = {
    "run_id": "VARCHAR(64)",
    "input_snapshot_json": "JSON",
    "model_config_json": "JSON",
    "data_sources_json": "JSON",
}
_AUDITED_TABLES = ("analysis_records", "market_reviews", "backtest_results")


def _ensure_sqlite_audit_columns(engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    table_columns = {
        table: {column["name"] for column in inspector.get_columns(table)}
        for table in _AUDITED_TABLES
        if table in existing_tables
    }

    with engine.begin() as connection:
        for table, existing_columns in table_columns.items():
            for column_name, column_type in _SQLITE_AUDIT_COLUMNS.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN {column_name} {column_type}")
                    )

    inspector = inspect(engine)
    with engine.begin() as connection:
        for table in table_columns:
            indexes = {index["name"] for index in inspector.get_indexes(table)}
            index_name = f"ix_{table}_run_id"
            if index_name not in indexes:
                connection.execute(
                    text(f"CREATE INDEX {index_name} ON {table} (run_id)")
                )


def ensure_database(engine=None) -> None:
    from storage.models import Base

    if engine is None:
        engine = get_engine()
    Base.metadata.create_all(engine)
    _ensure_sqlite_audit_columns(engine)


@contextmanager
def get_session(engine=None) -> Session:
    if engine is None:
        engine = get_engine()
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
