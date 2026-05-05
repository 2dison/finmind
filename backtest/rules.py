from __future__ import annotations

from dataclasses import dataclass

from backtest.types import BacktestConfig, PriceBar, SignalRecord


@dataclass(frozen=True)
class ExitDecision:
    entry_date: str
    entry_price: float
    exit_date: str
    exit_price: float
    exit_reason: str


class ExitRuleEngine:
    def __init__(self, config: BacktestConfig):
        self._config = config

    def decide_exit(
        self,
        signal: SignalRecord,
        prices: list[PriceBar],
        future_signals: list[SignalRecord],
    ) -> ExitDecision | None:
        prices = sorted(prices, key=lambda price: price.date)
        entry_index = self._find_entry_index(signal.trade_date, prices)
        if entry_index is None:
            return None

        entry = prices[entry_index]
        candidates: list[tuple[str, PriceBar]] = []

        if self._config.exit_rule == "signal_flip":
            flip = self._signal_flip_exit(signal, prices, future_signals)
            if flip is not None:
                candidates.append(("signal_flip", flip))
            else:
                candidates.append(("last_available", prices[-1]))
        else:
            fixed_exit = self._fixed_days_exit(entry_index, prices)
            candidates.append(("fixed_days", fixed_exit))

            if self._config.exit_rule == "mixed":
                flip = self._signal_flip_exit(signal, prices, future_signals)
                if flip is not None:
                    candidates.append(("signal_flip", flip))

                threshold = self._threshold_exit(entry, prices[entry_index + 1 :])
                if threshold is not None:
                    candidates.append(threshold)

        reason, exit_bar = min(candidates, key=self._exit_sort_key)
        return ExitDecision(
            entry_date=entry.date,
            entry_price=entry.close,
            exit_date=exit_bar.date,
            exit_price=exit_bar.close,
            exit_reason=reason,
        )

    def _exit_sort_key(self, item: tuple[str, PriceBar]) -> tuple[str, int]:
        reason, price = item
        priority = {
            "take_profit": 0,
            "stop_loss": 0,
            "signal_flip": 0,
            "fixed_days": 1,
            "last_available": 2,
        }
        return price.date, priority[reason]

    def _find_entry_index(self, signal_date: str, prices: list[PriceBar]) -> int | None:
        for idx, price in enumerate(prices):
            if price.date >= signal_date:
                return idx
        return None

    def _fixed_days_exit(self, entry_index: int, prices: list[PriceBar]) -> PriceBar:
        target_index = min(
            entry_index + max(self._config.hold_days - 1, 0), len(prices) - 1
        )
        return prices[target_index]

    def _signal_flip_exit(
        self,
        signal: SignalRecord,
        prices: list[PriceBar],
        future_signals: list[SignalRecord],
    ) -> PriceBar | None:
        if signal.action != "BUY":
            return None
        sell_dates = {
            s.trade_date
            for s in future_signals
            if s.ticker == signal.ticker and s.action == "SELL"
        }
        for price in prices:
            if price.date in sell_dates and price.date > signal.trade_date:
                return price
        return None

    def _threshold_exit(
        self, entry: PriceBar, future_prices: list[PriceBar]
    ) -> tuple[str, PriceBar] | None:
        for price in future_prices:
            if entry.close <= 0:
                high_pnl_pct = 0.0
                low_pnl_pct = 0.0
            else:
                high_pnl_pct = (price.high - entry.close) / entry.close
                low_pnl_pct = (price.low - entry.close) / entry.close
            if (
                self._config.stop_loss is not None
                and low_pnl_pct <= -self._config.stop_loss
            ):
                return "stop_loss", price
            if (
                self._config.take_profit is not None
                and high_pnl_pct >= self._config.take_profit
            ):
                return "take_profit", price
        return None
