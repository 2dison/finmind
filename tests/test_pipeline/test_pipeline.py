from unittest.mock import MagicMock, patch
from agents.common.states import AnalysisResult, AnalystSignal, FinalDecision
from storage.database import get_engine, get_session
from storage.models import AnalysisRecord, Base, RunRecord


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

