from __future__ import annotations

from dataclasses import dataclass, field

from backtest.rules import ExitRuleEngine
from backtest.types import (
    BacktestConfig,
    EquityPoint,
    PriceBar,
    SignalRecord,
    TradeRecord,
)


@dataclass(frozen=True)
class PortfolioResult:
    """Portfolio output with a realized-only equity curve.

    The equity curve includes START and trade exit points only. Open positions
    are not marked to market here, so position_value remains 0.0.
    """

    initial_capital: float
    final_capital: float
    trades: list[TradeRecord] = field(default_factory=list)
    equity_curve: list[EquityPoint] = field(default_factory=list)
    skipped_signals: int = 0
    missing_price_signals: int = 0


class PortfolioSimulator:
    def __init__(self, config: BacktestConfig):
        self._config = config
        self._rules = ExitRuleEngine(config)

    def run(
        self, signals: list[SignalRecord], prices: dict[str, list[PriceBar]]
    ) -> PortfolioResult:
        cash = self._config.initial_capital
        trades: list[TradeRecord] = []
        pending_pnl: list[tuple[str, float]] = []
        skipped = 0
        missing_prices = 0

        sorted_signals = sorted(signals, key=lambda s: (s.trade_date, s.ticker))
        for signal in sorted_signals:
            cash, pending_pnl = self._settle_due_pnl(
                cash, pending_pnl, signal.trade_date
            )
            if signal.action != "BUY":
                skipped += 1
                continue
            ticker_prices = prices.get(signal.ticker, [])
            if not ticker_prices:
                missing_prices += 1
                continue
            future_signals = [
                s
                for s in sorted_signals
                if s.ticker == signal.ticker and s.trade_date > signal.trade_date
            ]
            exit_decision = self._rules.decide_exit(
                signal, ticker_prices, future_signals
            )
            if exit_decision is None:
                missing_prices += 1
                continue

            position_size = min(
                signal.position_size or self._config.default_position_size,
                self._config.max_position_size,
            )
            position_value = cash * position_size
            if position_value <= 0 or exit_decision.entry_price <= 0:
                skipped += 1
                continue

            entry_cost = position_value * (
                self._config.fee_rate + self._config.slippage_rate
            )
            shares = (position_value - entry_cost) / exit_decision.entry_price
            gross_exit_value = shares * exit_decision.exit_price
            exit_cost = gross_exit_value * (
                self._config.fee_rate + self._config.slippage_rate
            )
            pnl = gross_exit_value - exit_cost - position_value
            pnl_pct = pnl / position_value if position_value else 0.0
            trade = TradeRecord(
                ticker=signal.ticker,
                entry_date=exit_decision.entry_date,
                exit_date=exit_decision.exit_date,
                entry_price=exit_decision.entry_price,
                exit_price=exit_decision.exit_price,
                action="BUY",
                position_size=position_size,
                shares=shares,
                pnl=round(pnl, 6),
                pnl_pct=round(pnl_pct, 6),
                exit_reason=exit_decision.exit_reason,
            )
            trades.append(trade)
            pending_pnl.append((trade.exit_date, trade.pnl))

        cash, pending_pnl = self._settle_due_pnl(cash, pending_pnl, None)
        equity_curve = self._build_equity_curve(trades)
        return PortfolioResult(
            initial_capital=self._config.initial_capital,
            final_capital=round(cash, 6),
            trades=trades,
            equity_curve=equity_curve,
            skipped_signals=skipped,
            missing_price_signals=missing_prices,
        )

    def _settle_due_pnl(
        self,
        cash: float,
        pending_pnl: list[tuple[str, float]],
        as_of_date: str | None,
    ) -> tuple[float, list[tuple[str, float]]]:
        remaining: list[tuple[str, float]] = []
        for exit_date, pnl in pending_pnl:
            if as_of_date is None or exit_date <= as_of_date:
                cash += pnl
            else:
                remaining.append((exit_date, pnl))
        return cash, remaining

    def _build_equity_curve(self, trades: list[TradeRecord]) -> list[EquityPoint]:
        points = [
            EquityPoint(
                date="START",
                cash=self._config.initial_capital,
                position_value=0.0,
                total_value=self._config.initial_capital,
                drawdown=0.0,
            )
        ]
        total = self._config.initial_capital
        peak = total
        for trade in sorted(trades, key=lambda t: t.exit_date):
            total += trade.pnl
            peak = max(peak, total)
            drawdown = (peak - total) / peak if peak > 0 else 0.0
            points.append(
                EquityPoint(
                    date=trade.exit_date,
                    cash=total,
                    position_value=0.0,
                    total_value=total,
                    drawdown=drawdown,
                )
            )
        return points
