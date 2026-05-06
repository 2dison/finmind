from storage.database import get_engine, get_session


def test_get_engine_returns_engine():
    engine = get_engine("sqlite:///:memory:")
    assert engine is not None


def test_get_session_returns_session():
    engine = get_engine("sqlite:///:memory:")
    with get_session(engine) as session:
        assert session is not None


from sqlalchemy import inspect

from storage.models import Base


def test_ensure_database_creates_run_observability_tables():
    from storage.database import ensure_database, get_engine

    engine = get_engine("sqlite:///:memory:")
    ensure_database(engine)
    inspector = inspect(engine)

    assert "run_records" in inspector.get_table_names()
    analysis_columns = {col["name"] for col in inspector.get_columns("analysis_records")}
    assert "run_id" in analysis_columns
    assert "model_config_json" in analysis_columns
