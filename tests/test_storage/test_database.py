import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import inspect, text

from storage.database import ensure_database, get_engine, get_session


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
    engine = get_engine("sqlite:///:memory:")
    ensure_database(engine)
    inspector = inspect(engine)

    assert "run_records" in inspector.get_table_names()
    analysis_columns = {col["name"] for col in inspector.get_columns("analysis_records")}
    assert "run_id" in analysis_columns
    assert "model_config_json" in analysis_columns


def test_ensure_database_upgrades_legacy_audit_tables():
    engine = get_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE analysis_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker VARCHAR(20) NOT NULL,
                trade_date DATE NOT NULL,
                mode VARCHAR(20) NOT NULL,
                signals_json JSON,
                decision_json JSON,
                report_md TEXT,
                created_at DATETIME
            )
        """))
        connection.execute(text("""
            CREATE TABLE market_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                review_date DATE NOT NULL,
                market VARCHAR(10) NOT NULL,
                review_md TEXT,
                created_at DATETIME
            )
        """))
        connection.execute(text("""
            CREATE TABLE backtest_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker VARCHAR(20) NOT NULL,
                strategy VARCHAR(50) NOT NULL,
                period VARCHAR(50),
                total_return FLOAT,
                max_drawdown FLOAT,
                sharpe_ratio FLOAT,
                win_rate FLOAT,
                trade_count INTEGER,
                metrics_json JSON,
                created_at DATETIME
            )
        """))

    ensure_database(engine)
    inspector = inspect(engine)
    expected_columns = {
        "run_id",
        "input_snapshot_json",
        "model_config_json",
        "data_sources_json",
    }

    for table in ("analysis_records", "market_reviews", "backtest_results"):
        columns = {column["name"] for column in inspector.get_columns(table)}
        assert expected_columns.issubset(columns)
        indexes = {index["name"] for index in inspector.get_indexes(table)}
        assert f"ix_{table}_run_id" in indexes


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
