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


def test_overlapping_trades_do_not_size_from_future_realized_pnl():
    signals = [
        SignalRecord("600519", "2024-01-02", "BUY", position_size=0.1),
        SignalRecord("000001", "2024-01-03", "BUY", position_size=0.1),
    ]
    prices = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-04", 200, 200, 200, 200),
        ],
        "000001": [
            PriceBar("000001", "2024-01-03", 100, 100, 100, 100),
            PriceBar("000001", "2024-01-04", 100, 100, 100, 100),
            PriceBar("000001", "2024-01-05", 100, 100, 100, 100),
        ],
    }
    result = PortfolioSimulator(
        BacktestConfig(initial_capital=10000.0, hold_days=3)
    ).run(signals, prices)

    assert result.trades[0].pnl == 1000.0
    assert result.trades[1].shares == 10.0
    assert result.final_capital == 11000.0


def test_missing_prices_are_counted():
    signals = [SignalRecord("600519", "2024-01-02", "BUY", position_size=0.1)]

    result = PortfolioSimulator(BacktestConfig(initial_capital=10000.0)).run(
        signals, {}
    )

    assert result.trades == []
    assert result.final_capital == 10000.0
    assert result.missing_price_signals == 1


def test_fees_and_slippage_reduce_pnl_and_final_capital():
    signals = [SignalRecord("600519", "2024-01-02", "BUY", position_size=0.1)]
    prices = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 110, 110, 110, 110),
        ]
    }

    result = PortfolioSimulator(
        BacktestConfig(
            initial_capital=10000.0,
            hold_days=2,
            fee_rate=0.01,
            slippage_rate=0.01,
        )
    ).run(signals, prices)

    assert result.trades[0].pnl == 56.44
    assert result.final_capital == 10056.44


def test_equity_curve_is_realized_start_and_exit_points_with_drawdown():
    signals = [SignalRecord("600519", "2024-01-02", "BUY", position_size=0.1)]
    prices = {
        "600519": [
            PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
            PriceBar("600519", "2024-01-03", 90, 90, 90, 90),
        ]
    }

    result = PortfolioSimulator(
        BacktestConfig(initial_capital=10000.0, hold_days=2)
    ).run(signals, prices)

    assert len(result.equity_curve) == 2
    assert result.equity_curve[0].date == "START"
    assert result.equity_curve[0].total_value == 10000.0
    assert result.equity_curve[0].position_value == 0.0
    assert result.equity_curve[1].date == "2024-01-03"
    assert result.equity_curve[1].total_value == 9900.0
    assert result.equity_curve[1].position_value == 0.0
    assert result.equity_curve[1].drawdown == 0.01
