import pytest
from finmind.backtest.engine import BacktestEngine


def make_sample_records(actions=None):
    if actions is None:
        actions = ["BUY", "BUY", "SELL", "HOLD", "BUY"]
    records = []
    dates = ["2024-01-02", "2024-01-05", "2024-01-10", "2024-01-15", "2024-01-20"]
    for i, (date, action) in enumerate(zip(dates, actions)):
        records.append({
            "ticker": "600519",
            "trade_date": date,
            "decision_json": {"action": action, "confidence": 0.8, "position_size": 0.05},
        })
    return records


def test_backtest_from_records_empty():
    engine = BacktestEngine()
    metrics = engine.run_from_records([])
    assert metrics.trade_count == 0
    assert metrics.total_return == 0.0


def test_backtest_from_records_with_mock_prices():
    engine = BacktestEngine(initial_capital=10000.0)
    records = make_sample_records(["BUY", "BUY", "HOLD"])
    price_data = {
        "600519": {
            "2024-01-02": 1800.0,
            "2024-01-05": 1820.0,
            "2024-01-10": 1850.0,
            "2024-01-15": 1840.0,
            "2024-01-20": 1860.0,
        }
    }
    metrics = engine.run_from_records(records, price_data=price_data, hold_days=3)
    assert metrics.trade_count >= 0
    assert isinstance(metrics.total_return, float)
    assert isinstance(metrics.max_drawdown, float)
    assert 0.0 <= metrics.win_rate <= 1.0


def test_backtest_metrics_fields():
    engine = BacktestEngine()
    records = make_sample_records(["BUY", "SELL"])
    metrics = engine.run_from_records(records)
    assert hasattr(metrics, "total_return")
    assert hasattr(metrics, "max_drawdown")
    assert hasattr(metrics, "sharpe_ratio")
    assert hasattr(metrics, "win_rate")
    assert hasattr(metrics, "trade_count")
    assert hasattr(metrics, "period")
