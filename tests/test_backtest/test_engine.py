from backtest.engine import BacktestEngine
from backtest.types import BacktestConfig, PriceBar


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


def test_backtest_engine_run_from_records_uses_real_prices():
    engine = BacktestEngine(initial_capital=10000.0)
    records = [
        {"ticker": "600519", "trade_date": "2024-01-02", "decision_json": {"action": "BUY", "position_size": 0.1}},
    ]
    price_bars = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 110, 110, 110, 110),
        ]
    }
    metrics = engine.run_from_records(records, price_data=price_bars, hold_days=2)
    assert metrics.total_return == 0.01
    assert metrics.trade_count == 1
    assert metrics.details["final_capital"] == 10100.0


def test_backtest_engine_run_from_records_uses_legacy_price_mapping():
    engine = BacktestEngine(initial_capital=10000.0)
    records = [
        {"ticker": "600519", "trade_date": "2024-01-02", "decision_json": {"action": "BUY", "position_size": 0.1}},
    ]
    price_data = {
        "600519": {
            "2024-01-02": 100.0,
            "2024-01-03": 110.0,
        }
    }

    metrics = engine.run_from_records(records, price_data=price_data, hold_days=2)

    assert metrics.total_return == 0.01
    assert metrics.trade_count == 1
    assert metrics.details["final_capital"] == 10100.0


def test_backtest_engine_run_from_records_uses_engine_config_hold_days():
    engine = BacktestEngine(initial_capital=10000.0, config={"hold_days": 2})
    records = [
        {"ticker": "600519", "trade_date": "2024-01-02", "decision_json": {"action": "BUY", "position_size": 0.1}},
    ]
    price_bars = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 110, 110, 110, 110),
            PriceBar("600519", "2024-01-04", 120, 120, 120, 120),
        ]
    }

    metrics = engine.run_from_records(records, price_data=price_bars)

    assert metrics.total_return == 0.01
    assert metrics.details["final_capital"] == 10100.0


def test_backtest_engine_run_from_records_explicit_hold_days_overrides_config():
    engine = BacktestEngine(initial_capital=10000.0, config={"hold_days": 2})
    records = [
        {"ticker": "600519", "trade_date": "2024-01-02", "decision_json": {"action": "BUY", "position_size": 0.1}},
    ]
    price_bars = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 110, 110, 110, 110),
            PriceBar("600519", "2024-01-04", 120, 120, 120, 120),
        ]
    }

    metrics = engine.run_from_records(records, price_data=price_bars, hold_days=3)

    assert metrics.total_return == 0.02
    assert metrics.details["final_capital"] == 10200.0


def test_backtest_engine_rejects_empty_csv_path(tmp_path):
    engine = BacktestEngine()
    missing = tmp_path / "missing.csv"
    try:
        engine.run_from_csv(signals_file=missing)
    except FileNotFoundError as exc:
        assert "missing.csv" in str(exc)
    else:
        raise AssertionError("run_from_csv should raise FileNotFoundError")


def test_backtest_engine_run_from_csv_loads_missing_prices_from_fetchers(
    tmp_path, monkeypatch
):
    signals_file = tmp_path / "signals.csv"
    signals_file.write_text(
        "ticker,trade_date,action,position_size\n"
        "600519,2024-01-05,BUY,0.1\n",
        encoding="utf-8",
    )
    calls = []

    class FakePriceLoader:
        def load_from_fetchers(self, tickers, start_date, end_date):
            calls.append((tickers, start_date, end_date))
            all_prices = [
                PriceBar("600519", "2024-01-05", 100, 100, 100, 100),
                PriceBar("600519", "2024-01-20", 110, 110, 110, 110),
            ]
            return {
                "600519": [
                    price for price in all_prices if start_date <= price.date <= end_date
                ]
            }

    monkeypatch.setattr("backtest.engine.PriceLoader", FakePriceLoader)

    metrics = BacktestEngine(initial_capital=10000.0).run_from_csv(
        signals_file=signals_file,
        config=BacktestConfig(hold_days=5),
    )

    assert calls == [(["600519"], "2024-01-05", "2024-01-20")]
    assert metrics.total_return == 0.01
    assert metrics.trade_count == 1
    assert metrics.details["initial_capital"] == 10000.0
    assert metrics.details["final_capital"] == 10100.0

