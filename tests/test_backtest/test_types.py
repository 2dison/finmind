from backtest.types import (
    BacktestConfig,
    EquityPoint,
    PriceBar,
    SignalRecord,
    TradeRecord,
)


def test_backtest_config_defaults():
    config = BacktestConfig()
    assert config.initial_capital == 100000.0
    assert config.hold_days == 5
    assert config.exit_rule == "fixed_days"
    assert config.default_position_size == 0.05
    assert config.max_position_size == 0.2
    assert config.fee_rate == 0.0
    assert config.slippage_rate == 0.0


def test_signal_and_trade_records_are_plain_dataclasses():
    signal = SignalRecord(
        ticker="600519",
        trade_date="2024-01-02",
        action="BUY",
        position_size=0.08,
        confidence=0.7,
        metadata={"source": "test"},
    )
    trade = TradeRecord(
        ticker="600519",
        entry_date="2024-01-02",
        exit_date="2024-01-05",
        entry_price=100.0,
        exit_price=110.0,
        action="BUY",
        position_size=0.08,
        shares=80.0,
        pnl=800.0,
        pnl_pct=0.1,
        exit_reason="fixed_days",
    )
    assert signal.action == "BUY"
    assert trade.exit_reason == "fixed_days"


def test_price_bar_and_equity_point_fields():
    price = PriceBar(
        ticker="600519",
        date="2024-01-02",
        open=99.0,
        high=111.0,
        low=98.0,
        close=108.0,
        volume=1000.0,
    )
    equity = EquityPoint(
        date="2024-01-02",
        cash=90000.0,
        position_value=10000.0,
        total_value=100000.0,
        drawdown=0.0,
    )
    assert price.close == 108.0
    assert equity.total_value == 100000.0
