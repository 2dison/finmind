from backtest.metrics import MetricsCalculator
from backtest.types import EquityPoint, TradeRecord


def test_metrics_calculator_computes_core_metrics():
    trades = [
        TradeRecord("600519", "2024-01-02", "2024-01-03", 100, 110, "BUY", 0.1, 10, 100, 0.1, "fixed_days"),
        TradeRecord("600519", "2024-01-04", "2024-01-05", 100, 90, "BUY", 0.1, 10, -100, -0.1, "fixed_days"),
    ]
    curve = [
        EquityPoint("START", 10000, 0, 10000, 0),
        EquityPoint("2024-01-03", 10100, 0, 10100, 0),
        EquityPoint("2024-01-05", 10000, 0, 10000, 0.009901),
    ]
    metrics = MetricsCalculator().calculate("600519", "2024-01-02 ~ 2024-01-05", 10000, 10000, trades, curve)
    assert metrics.total_return == 0.0
    assert metrics.trade_count == 2
    assert metrics.win_rate == 0.5
    assert metrics.details["avg_holding_days"] == 1.0
    assert metrics.details["winning_trades"] == 1
