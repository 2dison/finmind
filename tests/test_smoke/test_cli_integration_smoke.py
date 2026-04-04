from pathlib import Path

from typer.testing import CliRunner

import main
from agents.common.states import AnalysisResult, FinalDecision


runner = CliRunner()


def _fake_analysis_result(ticker: str) -> AnalysisResult:
    decision: FinalDecision = {
        "action": "HOLD",
        "confidence": 0.5,
        "reasoning": "cli-smoke",
        "position_size": 0.0,
    }
    return AnalysisResult(
        ticker=ticker,
        trade_date="2026-04-04",
        market="CN",
        mode="parallel",
        analyst_signals=[],
        final_decision=decision,
        report_markdown=f"# {ticker} cli smoke",
    )


def test_cli_analyze_command_smoke(monkeypatch):
    class FakePipeline:
        def __init__(self, config=None):
            self.config = config or {}

        def run(self, tickers, mode="parallel", trade_date=None, notify=False, selected_analysts=None):
            return [_fake_analysis_result(t) for t in tickers]

    monkeypatch.setattr("pipeline.pipeline.AnalysisPipeline", FakePipeline)
    monkeypatch.setattr(main, "_get_config", lambda: {"max_workers": 1})

    result = runner.invoke(main.app, ["analyze", "600519,000858", "--no-notify"])
    assert result.exit_code == 0
    assert "600519" in result.stdout
    assert "000858" in result.stdout
    assert "HOLD" in result.stdout


def test_cli_watchlist_list_smoke(tmp_path, monkeypatch):
    db_file = Path(tmp_path) / "watchlist_smoke.db"
    monkeypatch.setattr(main, "_get_config", lambda: {"database_url": f"sqlite:///{db_file.as_posix()}"})

    add_result = runner.invoke(
        main.app,
        ["watchlist", "add", "600519", "--market", "CN", "--tags", "消费,白酒"],
    )
    assert add_result.exit_code == 0

    list_result = runner.invoke(main.app, ["watchlist", "list"])
    assert list_result.exit_code == 0
    assert "600519" in list_result.stdout
