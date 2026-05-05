from backtest.portfolio import PortfolioSimulator
from backtest.types import BacktestConfig, PriceBar, SignalRecord


def test_portfolio_simulates_long_buy_signal():
    signals = [SignalRecord("600519", "2024-01-02", "BUY", position_size=0.1)]
    prices = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 110, 110, 110, 110),
        ]
    }
    result = PortfolioSimulator(
        BacktestConfig(initial_capital=10000.0, hold_days=2)
    ).run(signals, prices)
    assert len(result.trades) == 1
    assert result.trades[0].pnl == 100.0
    assert result.final_capital == 10100.0


def test_portfolio_skips_hold_and_default_sell():
    signals = [
        SignalRecord("600519", "2024-01-02", "HOLD"),
        SignalRecord("600519", "2024-01-03", "SELL"),
    ]
    prices = {"600519": [PriceBar("600519", "2024-01-02", 100, 100, 100, 100)]}
    result = PortfolioSimulator(BacktestConfig(initial_capital=10000.0)).run(
        signals, prices
    )
    assert result.trades == []
    assert result.final_capital == 10000.0


def test_position_size_is_capped():
    signals = [SignalRecord("600519", "2024-01-02", "BUY", position_size=0.9)]
    prices = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 100, 100, 100, 100),
        ]
    }
    result = PortfolioSimulator(
        BacktestConfig(
            initial_capital=10000.0, hold_days=2, max_position_size=0.2
        )
    ).run(signals, prices)
    assert result.trades[0].position_size == 0.2
