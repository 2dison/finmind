import pytest
from unittest.mock import MagicMock, patch
from finmind.agents.common.states import AnalysisResult, AnalystSignal, FinalDecision


def make_mock_result(ticker, action="BUY"):
    decision = FinalDecision(action=action, confidence=0.8, reasoning="test", position_size=0.1)
    signal = AnalystSignal("test_analyst", "bullish", 0.8, "Test")
    return AnalysisResult(
        ticker=ticker, trade_date="2024-01-15", market="CN",
        mode="parallel", analyst_signals=[signal],
        final_decision=decision, report_markdown=f"# {ticker}",
    )


def test_pipeline_init():
    from finmind.pipeline.pipeline import AnalysisPipeline
    pipeline = AnalysisPipeline()
    assert pipeline is not None


def test_pipeline_run_with_mock_engine():
    from finmind.pipeline.pipeline import AnalysisPipeline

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
    from finmind.pipeline.pipeline import AnalysisPipeline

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
