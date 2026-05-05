from pathlib import Path

from agents.common.states import BacktestMetrics
from backtest.reporter import BacktestReporter
from backtest.types import EquityPoint, TradeRecord


def test_reporter_writes_markdown_json_and_csv(tmp_path: Path):
    metrics = BacktestMetrics("600519", "2024-01-02 ~ 2024-01-05", 0.1, 0.02, 1.2, 0.5, 1, {"final_capital": 110000})
    trades = [TradeRecord("600519", "2024-01-02", "2024-01-05", 100, 110, "BUY", 0.1, 100, 1000, 0.1, "fixed_days")]
    curve = [
        EquityPoint("START", 100000, 0, 100000, 0),
        EquityPoint("2024-01-05", 101000, 0, 101000, 0),
    ]
    paths = BacktestReporter(tmp_path).write_all(metrics, trades, curve, {"ticker": "600519"})
    assert paths["markdown"].exists()
    assert paths["summary_json"].exists()
    assert paths["trades_csv"].exists()
    assert paths["equity_csv"].exists()
    assert "回测摘要" in paths["markdown"].read_text(encoding="utf-8")
