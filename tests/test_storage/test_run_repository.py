from datetime import datetime

import pytest

from storage.database import get_engine, get_session
from storage.models import AnalysisRecord, Base, RunRecord
from storage.repositories.run_repo import RunRepository


@pytest.fixture
def db_session():
    engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        yield session


def test_run_repository_creates_and_finishes_run(db_session):
    repo = RunRepository(db_session)

    run = repo.create(
        run_id="run_20260506_101500_abcd1234",
        run_type="analysis",
        status="running",
        input_json={"tickers": ["600519"], "mode": "parallel"},
        config_json={"llm_provider": "openai", "quick_model": "gpt-4.1-mini"},
    )
    assert run.id is not None
    assert run.run_id == "run_20260506_101500_abcd1234"
    assert run.status == "running"
    assert run.started_at is not None

    finished = repo.finish(
        "run_20260506_101500_abcd1234",
        status="success",
        output_json={"result_count": 1},
        artifact_json={"reports": ["results/600519.md"]},
    )
    assert finished.status == "success"
    assert finished.finished_at is not None
    assert finished.output_json["result_count"] == 1


def test_run_repository_records_failure(db_session):
    repo = RunRepository(db_session)
    repo.create(
        run_id="run_20260506_101501_deadbeef",
        run_type="backtest",
        status="running",
        input_json={"ticker": "600519"},
        config_json={},
    )

    failed = repo.fail("run_20260506_101501_deadbeef", "connection refused")
    assert failed.status == "failed"
    assert failed.error_message == "connection refused"
    assert failed.finished_at is not None


def test_run_repository_get_by_run_id_returns_none_for_missing(db_session):
    repo = RunRepository(db_session)
    assert repo.get_by_run_id("missing") is None


def test_analysis_record_accepts_run_audit_fields(db_session):
    started = datetime.utcnow()
    db_session.add(
        RunRecord(
            run_id="run_20260506_101502_feedface",
            run_type="analysis",
            status="success",
            input_json={"tickers": ["600519"]},
            config_json={"llm_provider": "openai"},
            started_at=started,
            finished_at=started,
        )
    )
    db_session.add(
        AnalysisRecord(
            run_id="run_20260506_101502_feedface",
            ticker="600519",
            trade_date=started.date(),
            mode="parallel",
            signals_json=[],
            decision_json={"action": "HOLD"},
            report_md="# report",
            input_snapshot_json={"ticker": "600519", "trade_date": started.date().isoformat()},
            model_config_json={"llm_provider": "openai", "quick_model": "gpt-4.1-mini"},
            data_sources_json={"price": [{"source": "efinance", "status": "success"}]},
        )
    )
    db_session.flush()

    row = db_session.query(AnalysisRecord).filter_by(ticker="600519").one()
    assert row.run_id == "run_20260506_101502_feedface"
    assert row.model_config_json["quick_model"] == "gpt-4.1-mini"
    assert row.data_sources_json["price"][0]["source"] == "efinance"
