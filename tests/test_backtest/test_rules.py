from backtest.rules import ExitRuleEngine
from backtest.types import BacktestConfig, PriceBar, SignalRecord


def _prices():
    return [
        PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
        PriceBar("600519", "2024-01-03", 100, 112, 99, 110),
        PriceBar("600519", "2024-01-04", 110, 111, 96, 98),
        PriceBar("600519", "2024-01-05", 98, 103, 97, 102),
    ]


def test_fixed_days_exit_uses_nth_future_bar():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(BacktestConfig(hold_days=2)).decide_exit(
        signal, _prices(), []
    )
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_price == 110.0
    assert decision.exit_reason == "fixed_days"


def test_take_profit_exits_before_fixed_days():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(
        BacktestConfig(hold_days=3, exit_rule="mixed", take_profit=0.1)
    ).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_reason == "take_profit"


def test_stop_loss_exits_before_fixed_days():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(
        BacktestConfig(hold_days=3, exit_rule="mixed", stop_loss=0.03)
    ).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-04"
    assert decision.exit_reason == "stop_loss"


def test_signal_flip_exits_on_sell_signal():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    future_signals = [SignalRecord("600519", "2024-01-04", "SELL")]
    decision = ExitRuleEngine(
        BacktestConfig(hold_days=3, exit_rule="signal_flip")
    ).decide_exit(signal, _prices(), future_signals)
    assert decision.exit_date == "2024-01-04"
    assert decision.exit_reason == "signal_flip"


def test_signal_flip_waits_for_sell_after_fixed_days():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    future_signals = [SignalRecord("600519", "2024-01-05", "SELL")]
    decision = ExitRuleEngine(
        BacktestConfig(hold_days=2, exit_rule="signal_flip")
    ).decide_exit(signal, _prices(), future_signals)
    assert decision.exit_date == "2024-01-05"
    assert decision.exit_reason == "signal_flip"


def test_signal_flip_without_sell_falls_back_to_last_available_bar():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(
        BacktestConfig(hold_days=2, exit_rule="signal_flip")
    ).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-05"
    assert decision.exit_price == 102.0
    assert decision.exit_reason == "last_available"


def test_same_bar_take_profit_and_stop_loss_uses_stop_loss():
    prices = [
        PriceBar("600519", "2024-01-02", 100, 100, 100, 100),
        PriceBar("600519", "2024-01-03", 100, 112, 96, 101),
        PriceBar("600519", "2024-01-04", 101, 102, 100, 101),
    ]
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(
        BacktestConfig(
            hold_days=3,
            exit_rule="mixed",
            take_profit=0.1,
            stop_loss=0.03,
        )
    ).decide_exit(signal, prices, [])
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_reason == "stop_loss"


def test_empty_prices_return_none():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(BacktestConfig()).decide_exit(signal, [], [])
    assert decision is None


def test_prices_are_sorted_before_deciding_exit():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    unsorted_prices = [_prices()[2], _prices()[0], _prices()[3], _prices()[1]]
    decision = ExitRuleEngine(BacktestConfig(hold_days=2)).decide_exit(
        signal, unsorted_prices, []
    )
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_price == 110.0
    assert decision.exit_reason == "fixed_days"


def test_non_positive_hold_days_exit_on_entry_bar():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(BacktestConfig(hold_days=0)).decide_exit(
        signal, _prices(), []
    )
    assert decision.exit_date == "2024-01-02"
    assert decision.exit_price == 100.0
    assert decision.exit_reason == "fixed_days"
