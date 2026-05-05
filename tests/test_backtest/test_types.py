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
    assert config.take_profit is None
    assert config.stop_loss is None
    assert config.default_position_size == 0.05
    assert config.max_position_size == 0.2
    assert config.fee_rate == 0.0
    assert config.slippage_rate == 0.0
    assert config.benchmark == "none"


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
    default_signal = SignalRecord(
        ticker="000001",
        trade_date="2024-01-03",
        action="HOLD",
    )
    assert signal.ticker == "600519"
    assert signal.trade_date == "2024-01-02"
    assert signal.action == "BUY"
    assert signal.position_size == 0.08
    assert signal.confidence == 0.7
    assert signal.metadata == {"source": "test"}
    assert default_signal.position_size == 0.05
    assert default_signal.confidence == 0.0
    assert default_signal.metadata == {}
    assert trade.ticker == "600519"
    assert trade.entry_date == "2024-01-02"
    assert trade.exit_date == "2024-01-05"
    assert trade.action == "BUY"
    assert trade.position_size == 0.08
    assert trade.shares == 80.0
    assert trade.entry_price == 100.0
    assert trade.exit_price == 110.0
    assert trade.pnl == 800.0
    assert trade.pnl_pct == 0.1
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
    default_price = PriceBar(
        ticker="000001",
        date="2024-01-03",
        open=10.0,
        high=11.0,
        low=9.0,
        close=10.5,
    )
    assert price.ticker == "600519"
    assert price.date == "2024-01-02"
    assert price.open == 99.0
    assert price.high == 111.0
    assert price.low == 98.0
    assert price.close == 108.0
    assert price.volume == 1000.0
    assert default_price.volume == 0.0
    assert equity.date == "2024-01-02"
    assert equity.cash == 90000.0
    assert equity.position_value == 10000.0
    assert equity.total_value == 100000.0
    assert equity.drawdown == 0.0
