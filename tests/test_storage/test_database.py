import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import inspect

from storage.database import get_engine, get_session


def _load_migration_module(filename):
    migration_path = Path(__file__).resolve().parents[2] / "alembic" / "versions" / filename
    spec = importlib.util.spec_from_file_location(filename.removesuffix(".py"), migration_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_get_engine_returns_engine():
    engine = get_engine("sqlite:///:memory:")
    assert engine is not None


def test_get_session_returns_session():
    engine = get_engine("sqlite:///:memory:")
    with get_session(engine) as session:
        assert session is not None

def test_ensure_database_creates_run_observability_tables():
    from storage.database import ensure_database, get_engine

    engine = get_engine("sqlite:///:memory:")
    ensure_database(engine)
    inspector = inspect(engine)

    assert "run_records" in inspector.get_table_names()
    analysis_columns = {col["name"] for col in inspector.get_columns("analysis_records")}
    assert "run_id" in analysis_columns
    assert "model_config_json" in analysis_columns


def test_run_observability_migration_uses_unique_run_id_index():
    engine = get_engine("sqlite:///:memory:")
    initial_migration = _load_migration_module("0001_initial_schema.py")
    run_observability_migration = _load_migration_module("0002_run_observability.py")

    with engine.begin() as connection:
        operations = Operations(MigrationContext.configure(connection))
        initial_migration.op = operations
        run_observability_migration.op = operations
        initial_migration.upgrade()
        run_observability_migration.upgrade()

    inspector = inspect(engine)
    indexes = {index["name"]: index for index in inspector.get_indexes("run_records")}
    run_id_index = indexes["ix_run_records_run_id"]
    unique_constraints = inspector.get_unique_constraints("run_records")

    assert run_id_index["column_names"] == ["run_id"]
    assert bool(run_id_index["unique"]) is True
    assert not [
        constraint
        for constraint in unique_constraints
        if constraint["column_names"] == ["run_id"]
    ]
