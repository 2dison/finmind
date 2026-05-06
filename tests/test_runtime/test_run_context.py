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
            "nested": {"smtp_password": "pw", "quick_model": "gpt-4.1-mini"},
            "list_value": [{"telegram_bot_token": "token"}],
        }
    )
    assert sanitized["llm_provider"] == "openai"
    assert sanitized["openai_api_key"] == "***REDACTED***"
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
