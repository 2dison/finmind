import pytest

from storage.database import get_engine, get_session
from storage.models import Base
from storage.repositories.run_repo import RunRepository


def test_generate_run_id_has_type_timestamp_and_suffix():
    from runtime.run_context import generate_run_id

    run_id = generate_run_id("analysis")
    assert run_id.startswith("analysis_")
    assert len(run_id.split("_")) == 4

    market_review_run_id = generate_run_id("market_review")
    assert market_review_run_id.startswith("market-review_")
    assert len(market_review_run_id.split("_")) == 4


def test_sanitize_config_redacts_secret_values():
    from runtime.run_context import sanitize_config

    sanitized = sanitize_config(
        {
            "llm_provider": "openai",
            "openai_api_key": "sk-secret",
            "database_url": "postgresql://user:pass@host/db",
            "nested": {"smtp_password": "pw", "quick_model": "gpt-4.1-mini"},
            "list_value": [{"telegram_bot_token": "token"}],
        }
    )
    sqlite_sanitized = sanitize_config({"database_url": "sqlite:///finmind.db"})
    assert sanitized["llm_provider"] == "openai"
    assert sanitized["openai_api_key"] == "***REDACTED***"
    assert sanitized["database_url"] == "***REDACTED***"
    assert sqlite_sanitized["database_url"] == "***REDACTED***"
    assert sanitized["nested"]["smtp_password"] == "***REDACTED***"
    assert sanitized["nested"]["quick_model"] == "gpt-4.1-mini"
    assert sanitized["list_value"][0]["telegram_bot_token"] == "***REDACTED***"


def test_run_context_starts_and_finishes_run():
    from runtime.run_context import RunContext

    engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        repo = RunRepository(session)
        ctx = RunContext(
            repo=repo,
            run_type="analysis",
            input_json={"tickers": ["600519"]},
            config_json={"llm_provider": "openai", "openai_api_key": "secret"},
            run_id="analysis_20260506_101500_abcd1234",
        )
        ctx.start()
        ctx.finish(output_json={"result_count": 1})

        row = repo.get_by_run_id("analysis_20260506_101500_abcd1234")
        assert row is not None
        assert row.status == "success"
        assert row.config_json["openai_api_key"] == "***REDACTED***"
        assert row.output_json["result_count"] == 1


def test_run_context_marks_failure():
    from runtime.run_context import RunContext

    engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        repo = RunRepository(session)
        ctx = RunContext(
            repo=repo,
            run_type="market_review",
            input_json={"markets": ["CN"]},
            config_json={},
            run_id="market_review_20260506_101501_deadbeef",
        )
        ctx.start()
        ctx.fail(RuntimeError("llm failed"))

        row = repo.get_by_run_id("market_review_20260506_101501_deadbeef")
        assert row.status == "failed"
        assert row.error_message == "llm failed"


def test_run_context_rejects_updates_after_terminal_state():
    from runtime.run_context import RunContext

    engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        repo = RunRepository(session)

        failed_ctx = RunContext(
            repo=repo,
            run_type="analysis",
            input_json={},
            config_json={},
            run_id="analysis_20260506_101502_failed001",
        )
        failed_ctx.start()
        failed_ctx.fail(RuntimeError("first failure"))
        with pytest.raises(RuntimeError, match="already finalized"):
            failed_ctx.finish(output_json={"result_count": 1})
        failed_row = repo.get_by_run_id("analysis_20260506_101502_failed001")
        assert failed_row.status == "failed"
        assert failed_row.error_message == "first failure"

        finished_ctx = RunContext(
            repo=repo,
            run_type="analysis",
            input_json={},
            config_json={},
            run_id="analysis_20260506_101503_success001",
        )
        finished_ctx.start()
        finished_ctx.finish(output_json={"result_count": 1})
        with pytest.raises(RuntimeError, match="already finalized"):
            finished_ctx.fail(RuntimeError("late failure"))
        with pytest.raises(RuntimeError, match="already finalized"):
            finished_ctx.finish(output_json={"result_count": 2})
        finished_row = repo.get_by_run_id("analysis_20260506_101503_success001")
        assert finished_row.status == "success"
        assert finished_row.error_message is None
        assert finished_row.output_json["result_count"] == 1
