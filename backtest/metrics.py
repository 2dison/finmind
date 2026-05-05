from __future__ import annotations

import math
from datetime import date

from agents.common.states import BacktestMetrics
from backtest.types import EquityPoint, TradeRecord


class MetricsCalculator:
    def calculate(
        self,
        ticker: str,
        period: str,
        initial_capital: float,
        final_capital: float,
        trades: list[TradeRecord],
        equity_curve: list[EquityPoint],
    ) -> BacktestMetrics:
        total_return = (final_capital - initial_capital) / initial_capital if initial_capital else 0.0
        win_rate = sum(1 for trade in trades if trade.pnl > 0) / len(trades) if trades else 0.0
        max_drawdown = max((point.drawdown for point in equity_curve), default=0.0)
        sharpe = self._sharpe(equity_curve)
        avg_holding_days = self._avg_holding_days(trades)
        annual_return = self._annual_return(total_return, period)
        period_days = self._period_span_days(period)
        details = {
            "initial_capital": initial_capital,
            "final_capital": round(final_capital, 2),
            "annual_return": round(annual_return, 4),
            "total_trades": len(trades),
            "winning_trades": sum(1 for trade in trades if trade.pnl > 0),
            "losing_trades": sum(1 for trade in trades if trade.pnl <= 0),
            "avg_pnl_pct": round(sum(trade.pnl_pct for trade in trades) / len(trades), 4) if trades else 0.0,
            "avg_holding_days": round(avg_holding_days, 2),
            "sharpe_mode": "realized_non_annualized",
        }
        if period_days is not None and period_days < 7:
            details["annual_return_unreliable"] = True
        return BacktestMetrics(
            ticker=ticker,
            period=period,
            total_return=round(total_return, 4),
            max_drawdown=round(max_drawdown, 4),
            sharpe_ratio=round(sharpe, 3),
            win_rate=round(win_rate, 4),
            trade_count=len(trades),
            details=details,
        )

    def _sharpe(self, equity_curve: list[EquityPoint], risk_free_rate: float = 0.0) -> float:
        if len(equity_curve) < 2:
            return 0.0
        returns = []
        for prev, cur in zip(equity_curve, equity_curve[1:]):
            if prev.total_value > 0:
                returns.append((cur.total_value - prev.total_value) / prev.total_value)
        if not returns:
            return 0.0
        avg_return = sum(returns) / len(returns)
        variance = sum((value - avg_return) ** 2 for value in returns) / len(returns)
        std_return = math.sqrt(variance)
        if std_return == 0:
            return 0.0
        return (avg_return - risk_free_rate) / std_return

    def _avg_holding_days(self, trades: list[TradeRecord]) -> float:
        if not trades:
            return 0.0
        durations = []
        for trade in trades:
            start = date.fromisoformat(trade.entry_date)
            end = date.fromisoformat(trade.exit_date)
            durations.append(max((end - start).days, 0))
        return sum(durations) / len(durations)

    def _period_span_days(self, period: str) -> int | None:
        if " ~ " not in period:
            return None
        start_text, end_text = period.split(" ~ ", 1)
        try:
            return max(
                (date.fromisoformat(end_text) - date.fromisoformat(start_text)).days,
                1,
            )
        except ValueError:
            return None

    def _annual_return(self, total_return: float, period: str) -> float:
        if 1 + total_return <= 0:
            return -1.0
        days = self._period_span_days(period)
        if days is None:
            return total_return
        return (1 + total_return) ** (365 / days) - 1
