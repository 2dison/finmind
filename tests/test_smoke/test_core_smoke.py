from unittest.mock import MagicMock

from typer.testing import CliRunner

from agents.common.states import AnalysisResult, FinalDecision
from main import app
from pipeline.pipeline import AnalysisPipeline
from scheduler.scheduler import FinMindScheduler


runner = CliRunner()


def _fake_result(ticker: str) -> AnalysisResult:
    decision: FinalDecision = {
        "action": "HOLD",
        "confidence": 0.6,
        "reasoning": "smoke-test",
        "position_size": 0.0,
    }
    return AnalysisResult(
        ticker=ticker,
        trade_date="2026-04-04",
        market="CN",
        mode="parallel",
        analyst_signals=[],
        final_decision=decision,
        report_markdown=f"# {ticker} report",
    )


def test_cli_help_smoke():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "analyze" in result.stdout
    assert "schedule" in result.stdout
    assert "backtest" in result.stdout
    assert "market-review" in result.stdout
    assert "watchlist" in result.stdout


def test_pipeline_single_ticker_smoke():
    pipeline = AnalysisPipeline(config={"max_workers": 1})
    pipeline._engine = MagicMock()
    pipeline._engine.analyze.return_value = _fake_result("600519")
    pipeline._save_results = MagicMock()
    pipeline._send_notifications = MagicMock()

    results = pipeline.run(["600519"], notify=False)

    assert len(results) == 1
    assert results[0].ticker == "600519"
    assert results[0].final_decision["action"] == "HOLD"
    pipeline._engine.analyze.assert_called_once()
    pipeline._save_results.assert_called_once()
    pipeline._send_notifications.assert_not_called()


def test_scheduler_run_once_smoke(monkeypatch):
    pipeline = MagicMock()
    pipeline.run.return_value = [_fake_result("600519")]
    scheduler = FinMindScheduler(
        pipeline=pipeline,
        config={"default_analysis_mode": "parallel"},
    )

    monkeypatch.setenv("STOCK_LIST", "600519,000858")
    monkeypatch.setattr(scheduler, "_is_trading_day", lambda market: True)
    monkeypatch.setattr("scheduler.scheduler.random.randint", lambda a, b: 0)
    monkeypatch.setattr("scheduler.scheduler.time.sleep", lambda _: None)

    scheduler.run_once(market="CN", force=True)

    pipeline.run.assert_called_once_with(["600519", "000858"], mode="parallel")
