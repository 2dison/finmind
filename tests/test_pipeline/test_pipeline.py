import pytest
from unittest.mock import MagicMock, patch
from agents.common.states import AnalysisResult, AnalystSignal, FinalDecision
from storage.database import get_engine, get_session
from storage.models import AnalysisRecord, MarketReview, RunRecord


def make_mock_result(ticker, action="BUY"):
    decision = FinalDecision(action=action, confidence=0.8, reasoning="test", position_size=0.1)
    signal = AnalystSignal("test_analyst", "bullish", 0.8, "Test")
    return AnalysisResult(
        ticker=ticker, trade_date="2024-01-15", market="CN",
        mode="parallel", analyst_signals=[signal],
        final_decision=decision, report_markdown=f"# {ticker}",
    )


def test_pipeline_init():
    from pipeline.pipeline import AnalysisPipeline
    pipeline = AnalysisPipeline()
    assert pipeline is not None


def test_pipeline_run_with_mock_engine():
    from pipeline.pipeline import AnalysisPipeline

    pipeline = AnalysisPipeline(config={"max_workers": 2})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine
    pipeline._dispatcher = MagicMock()
    pipeline._dispatcher.dispatch = MagicMock()

    with patch.object(pipeline, '_save_results'):
        results = pipeline.run(["600519", "000858"], mode="parallel", notify=False)

    assert len(results) == 2
    assert all(r.final_decision["action"] in ("BUY", "HOLD", "SELL") for r in results)


def test_pipeline_error_isolation():
    from pipeline.pipeline import AnalysisPipeline

    pipeline = AnalysisPipeline(config={"max_workers": 2})
    call_count = [0]

    def side_effect(ticker, *args, **kwargs):
        call_count[0] += 1
        if ticker == "FAIL":
            raise RuntimeError("Simulated failure")
        return make_mock_result(ticker)

    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = side_effect
    pipeline._engine = mock_engine

    with patch.object(pipeline, '_save_results'):
        results = pipeline.run(["600519", "FAIL", "000858"], notify=False)

    assert len(results) >= 2
    tickers = [r.ticker for r in results]
    assert "600519" in tickers
    assert "000858" in tickers


def test_pipeline_persists_successful_run_context(tmp_path, monkeypatch):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_run.db"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": f"sqlite:///{db_file.as_posix()}", "llm_provider": "openai", "quick_model": "gpt-4.1-mini"})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine

    results = pipeline.run(["600519"], mode="parallel", notify=False)
    assert len(results) == 1

    engine = get_engine(f"sqlite:///{db_file.as_posix()}")
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        analysis = session.query(AnalysisRecord).one()
        assert run.status == "success"
        assert run.run_type == "analysis"
        assert run.output_json["result_count"] == 1
        assert analysis.run_id == run.run_id
        assert analysis.model_config_json["quick_model"] == "gpt-4.1-mini"
        assert analysis.data_sources_json == {
            "analysis_tools": "runtime tool calls include audit payloads when get_stock_data is used"
        }


def test_pipeline_marks_partial_success_when_some_tickers_fail(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_partial_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": db_url})

    def side_effect(ticker, *args, **kwargs):
        if ticker == "FAIL":
            raise RuntimeError("Simulated failure")
        return make_mock_result(ticker)

    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = side_effect
    pipeline._engine = mock_engine

    results = pipeline.run(["600519", "FAIL"], mode="parallel", notify=False)
    assert len(results) == 2

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.status == "partial_success"


def test_pipeline_marks_failed_when_all_tickers_fail(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_failed_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": db_url})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = RuntimeError("Simulated failure")
    pipeline._engine = mock_engine

    results = pipeline.run(["FAIL1", "FAIL2"], mode="parallel", notify=False)
    assert len(results) == 2

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.status == "failed"


def test_pipeline_redacts_sensitive_config_in_run_and_analysis_records(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_redacted_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={
        "max_workers": 1,
        "database_url": db_url,
        "openai_api_key": "sk-secret",
        "quick_model": "gpt-4.1-mini",
    })
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine

    pipeline.run(["600519"], mode="parallel", notify=False)

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        analysis = session.query(AnalysisRecord).one()
        assert run.config_json["openai_api_key"] == "***REDACTED***"
        assert run.config_json["database_url"] == "***REDACTED***"
        assert analysis.model_config_json["openai_api_key"] == "***REDACTED***"
        assert analysis.model_config_json["database_url"] == "***REDACTED***"


def test_pipeline_uses_same_run_id_for_multiple_analysis_records(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_multi_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": db_url})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine

    pipeline.run(["600519", "000858"], mode="parallel", notify=False)

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        analyses = session.query(AnalysisRecord).all()
        assert len(analyses) == 2
        assert {analysis.run_id for analysis in analyses} == {run.run_id}


def test_pipeline_appends_audit_section_to_reports(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "audit_report.db"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": f"sqlite:///{db_file.as_posix()}", "llm_provider": "openai"})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine

    result = pipeline.run(["600519"], notify=False)[0]
    assert "## 运行审计" in result.report_markdown
    assert "运行 ID" in result.report_markdown
    assert "模型供应商" in result.report_markdown


def test_pipeline_audit_section_is_idempotent_and_refreshes_run_id(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "audit_idempotent.db"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": f"sqlite:///{db_file.as_posix()}", "llm_provider": "openai"})
    result = make_mock_result("600519")

    pipeline._append_audit_section(result, "analysis_old")
    pipeline._append_audit_section(result, "analysis_new")

    assert result.report_markdown.count("## 运行审计") == 1
    assert "analysis_new" in result.report_markdown
    assert "analysis_old" not in result.report_markdown


def test_pipeline_failure_result_includes_audit_section(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "audit_failure.db"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": f"sqlite:///{db_file.as_posix()}", "llm_provider": "openai"})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = RuntimeError("Simulated failure")
    pipeline._engine = mock_engine

    result = pipeline.run(["FAIL"], notify=False)[0]
    assert "Analysis Failed" in result.report_markdown
    assert "## 运行审计" in result.report_markdown
    assert "运行 ID" in result.report_markdown


def test_pipeline_audit_section_does_not_expose_sensitive_config(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "audit_sensitive.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={
        "max_workers": 1,
        "database_url": db_url,
        "llm_provider": "openai",
        "openai_api_key": "sk-secret",
        "quick_model": "gpt-4.1-mini",
        "deep_model": "gpt-4.1",
    })
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine

    result = pipeline.run(["600519"], notify=False)[0]
    assert "## 运行审计" in result.report_markdown
    assert "openai_api_key" not in result.report_markdown
    assert "database_url" not in result.report_markdown
    assert "sk-secret" not in result.report_markdown
    assert db_url not in result.report_markdown


def test_pipeline_marks_run_failed_when_notification_raises(tmp_path):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "pipeline_notify_failed_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"max_workers": 1, "database_url": db_url})
    mock_engine = MagicMock()
    mock_engine.analyze.side_effect = lambda ticker, *args, **kwargs: make_mock_result(ticker)
    pipeline._engine = mock_engine
    pipeline._dispatcher = MagicMock()
    pipeline._dispatcher.dispatch.side_effect = RuntimeError("Notification failed")

    with pytest.raises(RuntimeError, match="Notification failed"):
        pipeline.run(["600519"], mode="parallel", notify=True)

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.status == "failed"
        assert run.error_message == "Notification failed"


def test_pipeline_market_review_persists_run_context(tmp_path, monkeypatch):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "market_run.db"
    pipeline = AnalysisPipeline(config={"database_url": f"sqlite:///{db_file.as_posix()}", "litellm_model": "gpt-4.1-mini"})
    monkeypatch.setattr(
        pipeline,
        "_generate_market_review",
        lambda market: __import__("agents.common.states", fromlist=["MarketReviewResult"]).MarketReviewResult(
            date="2026-05-06",
            market=market,
            summary="summary",
            strategy_suggestion="strategy",
            report_markdown="# review",
        ),
    )

    reviews = pipeline.run_market_review(["CN"], notify=False)
    assert len(reviews) == 1

    engine = get_engine(f"sqlite:///{db_file.as_posix()}")
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        review = session.query(MarketReview).one()
        assert run.run_type == "market_review"
        assert run.status == "success"
        assert review.run_id == run.run_id
        assert "## 运行审计" in review.review_md
        assert "数据来源" in review.review_md
        assert review.data_sources_json == {
            "analysis_tools": "runtime tool calls include audit payloads when get_stock_data is used"
        }


def test_pipeline_market_review_marks_partial_success(tmp_path, monkeypatch):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "market_partial_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"database_url": db_url, "litellm_model": "gpt-4.1-mini"})

    def generate(market):
        if market == "HK":
            raise RuntimeError("HK failed")
        return __import__("agents.common.states", fromlist=["MarketReviewResult"]).MarketReviewResult(
            date="2026-05-06",
            market=market,
            summary="summary",
            strategy_suggestion="strategy",
            report_markdown="# review",
        )

    monkeypatch.setattr(pipeline, "_generate_market_review", generate)

    reviews = pipeline.run_market_review(["CN", "HK"], notify=False)
    assert [review.market for review in reviews] == ["CN"]

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.status == "partial_success"
        assert run.output_json["review_count"] == 1
        assert run.output_json["markets"] == ["CN"]
        assert run.output_json["failed_markets"] == ["HK"]


def test_pipeline_market_review_marks_failed_when_all_markets_fail(tmp_path, monkeypatch):
    from pipeline.pipeline import AnalysisPipeline

    db_file = tmp_path / "market_failed_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    pipeline = AnalysisPipeline(config={"database_url": db_url, "litellm_model": "gpt-4.1-mini"})
    monkeypatch.setattr(pipeline, "_generate_market_review", MagicMock(side_effect=RuntimeError("review failed")))

    reviews = pipeline.run_market_review(["CN", "HK"], notify=False)
    assert reviews == []

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.status == "failed"
        assert run.output_json["review_count"] == 0
        assert run.output_json["markets"] == []
        assert run.output_json["failed_markets"] == ["CN", "HK"]

