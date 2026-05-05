import math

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


def test_metrics_calculator_reports_drawdown_and_normal_annual_return():
    curve = [
        EquityPoint("START", 10000, 0, 10000, 0),
        EquityPoint("2024-01-03", 11000, 0, 11000, 0),
        EquityPoint("2024-01-05", 10500, 0, 10500, 0.045455),
    ]
    metrics = MetricsCalculator().calculate("600519", "2024-01-02 ~ 2024-01-05", 10000, 10500, [], curve)

    assert metrics.total_return == 0.05
    assert metrics.max_drawdown == 0.0455
    assert metrics.details["annual_return"] == round((1 + 0.05) ** (365 / 3) - 1, 4)


def test_metrics_calculator_handles_empty_inputs_and_zero_initial_capital():
    metrics = MetricsCalculator().calculate("600519", "2024-01-02 ~ 2024-01-05", 0, 1000, [], [])

    assert metrics.total_return == 0.0
    assert metrics.max_drawdown == 0.0
    assert metrics.sharpe_ratio == 0.0
    assert metrics.win_rate == 0.0
    assert metrics.trade_count == 0
    assert metrics.details["annual_return"] == 0.0
    assert metrics.details["avg_pnl_pct"] == 0.0
    assert metrics.details["avg_holding_days"] == 0.0


def test_metrics_calculator_falls_back_for_invalid_period_dates():
    metrics = MetricsCalculator().calculate("600519", "bad-date ~ 2024-01-05", 10000, 11000, [], [])

    assert metrics.total_return == 0.1
    assert metrics.details["annual_return"] == 0.1


def test_metrics_calculator_caps_annual_return_when_total_loss_exceeds_100_percent():
    metrics = MetricsCalculator().calculate("600519", "2024-01-02 ~ 2024-01-05", 10000, -1000, [], [])

    assert metrics.total_return == -1.1
    assert metrics.details["annual_return"] == -1.0


def test_metrics_calculator_uses_non_annualized_realized_sharpe():
    curve = [
        EquityPoint("START", 10000, 0, 10000, 0),
        EquityPoint("2024-01-03", 11000, 0, 11000, 0),
        EquityPoint("2024-01-05", 10000, 0, 10000, 0.090909),
        EquityPoint("2024-01-08", 12000, 0, 12000, 0),
    ]
    metrics = MetricsCalculator().calculate("600519", "2024-01-02 ~ 2024-01-08", 10000, 12000, [], curve)

    returns = [0.1, -1000 / 11000, 0.2]
    avg_return = sum(returns) / len(returns)
    std_return = math.sqrt(sum((value - avg_return) ** 2 for value in returns) / len(returns))
    expected_sharpe = avg_return / std_return

    assert math.isfinite(metrics.sharpe_ratio)
    assert metrics.sharpe_ratio == round(expected_sharpe, 3)


def test_metrics_marks_annual_unreliable_when_period_under_seven_days():
    metrics = MetricsCalculator().calculate(
        "600519", "2024-01-02 ~ 2024-01-05", 10000, 11000, [], []
    )
    assert metrics.details.get("annual_return_unreliable") is True


def test_metrics_no_unreliable_flag_when_period_at_least_seven_days():
    metrics = MetricsCalculator().calculate(
        "600519", "2024-01-02 ~ 2024-01-09", 10000, 11000, [], []
    )
    assert "annual_return_unreliable" not in metrics.details
