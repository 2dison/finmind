# Backtest Enhancement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade FinMind's existing simplified backtest command into a usable, testable backtesting system for historical AI trading signals.

**Architecture:** Keep `BacktestEngine` as the public orchestration facade, but split the internals into focused modules for signals, prices, rules, portfolio simulation, metrics, and reporting. Preserve current `run_from_records()` / `run_from_db()` compatibility while adding CSV input, real price handling, markdown reports, and data exports.

**Tech Stack:** Python 3.10+, Typer, Rich, Pandas, SQLAlchemy, pytest, existing `DataFetcherManager`, existing `BacktestMetrics`.

---

## File Structure

Create these focused modules under `backtest/`:

| File | Responsibility |
| --- | --- |
| `backtest/types.py` | Shared dataclasses and literals for signals, prices, trades, equity points, config, and result bundles. |
| `backtest/signal_loader.py` | Load signals from in-memory records, SQLAlchemy database records, and CSV files. |
| `backtest/price_loader.py` | Load OHLCV prices from CSV or existing fetchers, normalize dates and columns. |
| `backtest/rules.py` | Convert signals and prices into exit decisions using fixed days, signal flip, take profit, and stop loss. |
| `backtest/portfolio.py` | Simulate cash, positions, trades, and daily equity curve. |
| `backtest/metrics.py` | Calculate performance metrics from trades and equity curve. |
| `backtest/reporter.py` | Write markdown reports, summary JSON, trades CSV, and equity curve CSV. |

Modify these existing files:

| File | Change |
| --- | --- |
| `backtest/engine.py` | Delegate to new modules while preserving existing public methods. |
| `main.py` | Extend `backtest` command parameters and output handling. |
| `README.md` | Add the enhanced backtest examples after implementation. |

Add or extend these tests:

| File | Coverage |
| --- | --- |
| `tests/test_backtest/test_types.py` | Dataclass defaults and result structure. |
| `tests/test_backtest/test_signal_loader.py` | Record, DB-style, and CSV signal loading. |
| `tests/test_backtest/test_price_loader.py` | CSV price loading and fetcher fallback normalization. |
| `tests/test_backtest/test_rules.py` | Fixed-day, signal-flip, take-profit, stop-loss exits. |
| `tests/test_backtest/test_portfolio.py` | Cash, position sizing, long-only behavior, equity curve. |
| `tests/test_backtest/test_metrics.py` | Total return, annual return, max drawdown, Sharpe, win rate. |
| `tests/test_backtest/test_reporter.py` | Markdown, JSON, trades CSV, equity CSV outputs. |
| `tests/test_backtest/test_engine.py` | Keep existing tests and add full engine scenarios. |
| `tests/test_smoke/test_cli_integration_smoke.py` | Add CLI backtest smoke tests. |

---

## Task 1: Shared Backtest Types

**Files:**
- Create: `backtest/types.py`
- Test: `tests/test_backtest/test_types.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_backtest/test_types.py`:

```python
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
    price = PriceBar(ticker="600519", date="2024-01-02", open=99.0, high=111.0, low=98.0, close=108.0, volume=1000.0)
    equity = EquityPoint(date="2024-01-02", cash=90000.0, position_value=10000.0, total_value=100000.0, drawdown=0.0)
    assert price.close == 108.0
    assert equity.total_value == 100000.0
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_types.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.types'`.

- [ ] **Step 3: Implement shared types**

Create `backtest/types.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Action = Literal["BUY", "HOLD", "SELL"]
ExitRule = Literal["fixed_days", "signal_flip", "mixed"]
BenchmarkMode = Literal["none", "buy_hold"]


@dataclass(frozen=True)
class SignalRecord:
    ticker: str
    trade_date: str
    action: Action
    position_size: float = 0.05
    confidence: float = 0.0
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class PriceBar:
    ticker: str
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass(frozen=True)
class TradeRecord:
    ticker: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    action: Action
    position_size: float
    shares: float
    pnl: float
    pnl_pct: float
    exit_reason: str


@dataclass(frozen=True)
class EquityPoint:
    date: str
    cash: float
    position_value: float
    total_value: float
    drawdown: float


@dataclass(frozen=True)
class BacktestConfig:
    initial_capital: float = 100000.0
    hold_days: int = 5
    exit_rule: ExitRule = "fixed_days"
    take_profit: float | None = None
    stop_loss: float | None = None
    default_position_size: float = 0.05
    max_position_size: float = 0.2
    fee_rate: float = 0.0
    slippage_rate: float = 0.0
    benchmark: BenchmarkMode = "none"
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_backtest/test_types.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/types.py tests/test_backtest/test_types.py
git commit -m "feat(backtest): add shared backtest types"
```

---

## Task 2: Signal Loading

**Files:**
- Create: `backtest/signal_loader.py`
- Test: `tests/test_backtest/test_signal_loader.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_signal_loader.py`:

```python
from pathlib import Path

import pandas as pd
import pytest

from backtest.signal_loader import SignalLoader


def test_load_from_records_normalizes_decision_json():
    records = [
        {
            "ticker": "600519",
            "trade_date": "2024-01-02",
            "decision_json": {"action": "BUY", "position_size": 0.12, "confidence": 0.8},
        },
        {
            "ticker": "000858",
            "trade_date": "2024-01-03",
            "decision_json": {"action": "HOLD"},
        },
    ]
    signals = SignalLoader().load_from_records(records)
    assert [s.ticker for s in signals] == ["600519", "000858"]
    assert signals[0].action == "BUY"
    assert signals[0].position_size == 0.12
    assert signals[1].position_size == 0.05


def test_load_from_csv_requires_minimum_columns(tmp_path: Path):
    path = tmp_path / "signals.csv"
    pd.DataFrame([
        {"ticker": "600519", "trade_date": "2024-01-02", "action": "BUY", "position_size": 0.1, "confidence": 0.7},
    ]).to_csv(path, index=False)
    signals = SignalLoader().load_from_csv(path)
    assert len(signals) == 1
    assert signals[0].ticker == "600519"
    assert signals[0].action == "BUY"


def test_load_from_csv_reports_missing_columns(tmp_path: Path):
    path = tmp_path / "bad_signals.csv"
    pd.DataFrame([{"ticker": "600519", "action": "BUY"}]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Missing signal columns: trade_date"):
        SignalLoader().load_from_csv(path)
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_signal_loader.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.signal_loader'`.

- [ ] **Step 3: Implement signal loader**

Create `backtest/signal_loader.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from backtest.types import Action, SignalRecord

REQUIRED_SIGNAL_COLUMNS = {"ticker", "trade_date", "action"}
VALID_ACTIONS = {"BUY", "HOLD", "SELL"}


class SignalLoader:
    def load_from_records(self, records: Iterable[dict]) -> list[SignalRecord]:
        signals: list[SignalRecord] = []
        for record in records:
            decision = record.get("decision_json") or {}
            action = self._normalize_action(decision.get("action", "HOLD"))
            signals.append(
                SignalRecord(
                    ticker=str(record["ticker"]),
                    trade_date=str(record["trade_date"]),
                    action=action,
                    position_size=float(decision.get("position_size", 0.05) or 0.05),
                    confidence=float(decision.get("confidence", 0.0) or 0.0),
                    metadata={"raw_decision": decision},
                )
            )
        return sorted(signals, key=lambda s: (s.trade_date, s.ticker))

    def load_from_csv(self, path: str | Path) -> list[SignalRecord]:
        df = pd.read_csv(path)
        missing = sorted(REQUIRED_SIGNAL_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing signal columns: {', '.join(missing)}")

        records = []
        for row in df.to_dict(orient="records"):
            action = self._normalize_action(row["action"])
            records.append(
                SignalRecord(
                    ticker=str(row["ticker"]),
                    trade_date=str(row["trade_date"]),
                    action=action,
                    position_size=float(row.get("position_size", 0.05) or 0.05),
                    confidence=float(row.get("confidence", 0.0) or 0.0),
                    metadata={"source": "csv"},
                )
            )
        return sorted(records, key=lambda s: (s.trade_date, s.ticker))

    def _normalize_action(self, value: object) -> Action:
        action = str(value or "HOLD").upper()
        if action not in VALID_ACTIONS:
            raise ValueError(f"Invalid signal action: {value}")
        return action  # type: ignore[return-value]
```

- [ ] **Step 4: Run tests and existing backtest tests**

Run:

```bash
python -m pytest tests/test_backtest/test_signal_loader.py tests/test_backtest/test_types.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/signal_loader.py tests/test_backtest/test_signal_loader.py
git commit -m "feat(backtest): load signals from records and csv"
```

---

## Task 3: Price Loading

**Files:**
- Create: `backtest/price_loader.py`
- Test: `tests/test_backtest/test_price_loader.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_price_loader.py`:

```python
from pathlib import Path

import pandas as pd
import pytest

from backtest.price_loader import PriceLoader


def test_load_from_csv_groups_prices_by_ticker(tmp_path: Path):
    path = tmp_path / "prices.csv"
    pd.DataFrame([
        {"ticker": "600519", "date": "2024-01-02", "open": 99, "high": 101, "low": 98, "close": 100, "volume": 1000},
        {"ticker": "600519", "date": "2024-01-03", "open": 100, "high": 106, "low": 99, "close": 105, "volume": 1100},
    ]).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    assert list(prices) == ["600519"]
    assert prices["600519"][0].date == "2024-01-02"
    assert prices["600519"][1].close == 105.0


def test_load_from_csv_accepts_close_only(tmp_path: Path):
    path = tmp_path / "prices_close_only.csv"
    pd.DataFrame([
        {"ticker": "600519", "date": "2024-01-02", "close": 100},
    ]).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    bar = prices["600519"][0]
    assert bar.open == 100.0
    assert bar.high == 100.0
    assert bar.low == 100.0


def test_load_from_csv_reports_missing_columns(tmp_path: Path):
    path = tmp_path / "bad_prices.csv"
    pd.DataFrame([{"ticker": "600519", "date": "2024-01-02"}]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Missing price columns: close"):
        PriceLoader().load_from_csv(path)
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_price_loader.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.price_loader'`.

- [ ] **Step 3: Implement price loader**

Create `backtest/price_loader.py`:

```python
from __future__ import annotations

from pathlib import Path

import pandas as pd

from data.base import DataFetcherManager
from data.tools import _register_fetchers
from backtest.types import PriceBar

REQUIRED_PRICE_COLUMNS = {"ticker", "date", "close"}


class PriceLoader:
    def __init__(self, manager: DataFetcherManager | None = None):
        self._manager = manager or DataFetcherManager()
        _register_fetchers()

    def load_from_csv(self, path: str | Path) -> dict[str, list[PriceBar]]:
        df = pd.read_csv(path)
        missing = sorted(REQUIRED_PRICE_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing price columns: {', '.join(missing)}")
        return self._from_dataframe(df)

    def load_from_fetchers(self, tickers: list[str], start_date: str, end_date: str) -> dict[str, list[PriceBar]]:
        result: dict[str, list[PriceBar]] = {}
        for ticker in tickers:
            fetcher = self._manager.get_fetcher(ticker)
            df = fetcher.get_stock_data(ticker, start_date, end_date)
            if df.empty:
                result[ticker] = []
                continue
            if "ticker" not in df.columns:
                df = df.copy()
                df["ticker"] = ticker
            result.update(self._from_dataframe(df))
        return result

    def _from_dataframe(self, df: pd.DataFrame) -> dict[str, list[PriceBar]]:
        normalized = df.copy()
        normalized["date"] = pd.to_datetime(normalized["date"]).dt.strftime("%Y-%m-%d")
        for column in ["open", "high", "low"]:
            if column not in normalized.columns:
                normalized[column] = normalized["close"]
        if "volume" not in normalized.columns:
            normalized["volume"] = 0.0

        prices: dict[str, list[PriceBar]] = {}
        for row in normalized.sort_values(["ticker", "date"]).to_dict(orient="records"):
            ticker = str(row["ticker"])
            prices.setdefault(ticker, []).append(
                PriceBar(
                    ticker=ticker,
                    date=str(row["date"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume", 0.0) or 0.0),
                )
            )
        return prices
```

- [ ] **Step 4: Run tests**

Run:

```bash
python -m pytest tests/test_backtest/test_price_loader.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/price_loader.py tests/test_backtest/test_price_loader.py
git commit -m "feat(backtest): load historical prices for backtests"
```

---

## Task 4: Trade Exit Rules

**Files:**
- Create: `backtest/rules.py`
- Test: `tests/test_backtest/test_rules.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_rules.py`:

```python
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
    decision = ExitRuleEngine(BacktestConfig(hold_days=2)).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_price == 110.0
    assert decision.exit_reason == "fixed_days"


def test_take_profit_exits_before_fixed_days():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(BacktestConfig(hold_days=3, exit_rule="mixed", take_profit=0.1)).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-03"
    assert decision.exit_reason == "take_profit"


def test_stop_loss_exits_before_fixed_days():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    decision = ExitRuleEngine(BacktestConfig(hold_days=3, exit_rule="mixed", stop_loss=0.03)).decide_exit(signal, _prices(), [])
    assert decision.exit_date == "2024-01-04"
    assert decision.exit_reason == "stop_loss"


def test_signal_flip_exits_on_sell_signal():
    signal = SignalRecord("600519", "2024-01-02", "BUY")
    future_signals = [SignalRecord("600519", "2024-01-04", "SELL")]
    decision = ExitRuleEngine(BacktestConfig(hold_days=3, exit_rule="signal_flip")).decide_exit(signal, _prices(), future_signals)
    assert decision.exit_date == "2024-01-04"
    assert decision.exit_reason == "signal_flip"
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_rules.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.rules'`.

- [ ] **Step 3: Implement rule engine**

Create `backtest/rules.py`:

```python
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
        entry_index = self._find_entry_index(signal.trade_date, prices)
        if entry_index is None:
            return None

        entry = prices[entry_index]
        candidates: list[tuple[str, PriceBar]] = []
        fixed_exit = self._fixed_days_exit(entry_index, prices)
        candidates.append(("fixed_days", fixed_exit))

        if self._config.exit_rule in {"signal_flip", "mixed"}:
            flip = self._signal_flip_exit(signal, prices, future_signals)
            if flip is not None:
                candidates.append(("signal_flip", flip))

        if self._config.exit_rule == "mixed":
            threshold = self._threshold_exit(entry, prices[entry_index + 1:])
            if threshold is not None:
                candidates.append(threshold)

        reason, exit_bar = min(candidates, key=lambda item: item[1].date)
        return ExitDecision(
            entry_date=entry.date,
            entry_price=entry.close,
            exit_date=exit_bar.date,
            exit_price=exit_bar.close,
            exit_reason=reason,
        )

    def _find_entry_index(self, signal_date: str, prices: list[PriceBar]) -> int | None:
        for idx, price in enumerate(prices):
            if price.date >= signal_date:
                return idx
        return None

    def _fixed_days_exit(self, entry_index: int, prices: list[PriceBar]) -> PriceBar:
        target_index = min(entry_index + max(self._config.hold_days - 1, 0), len(prices) - 1)
        return prices[target_index]

    def _signal_flip_exit(
        self,
        signal: SignalRecord,
        prices: list[PriceBar],
        future_signals: list[SignalRecord],
    ) -> PriceBar | None:
        if signal.action != "BUY":
            return None
        sell_dates = {s.trade_date for s in future_signals if s.ticker == signal.ticker and s.action == "SELL"}
        for price in prices:
            if price.date in sell_dates and price.date > signal.trade_date:
                return price
        return None

    def _threshold_exit(self, entry: PriceBar, future_prices: list[PriceBar]) -> tuple[str, PriceBar] | None:
        for price in future_prices:
            pnl_pct = (price.close - entry.close) / entry.close if entry.close > 0 else 0.0
            if self._config.take_profit is not None and pnl_pct >= self._config.take_profit:
                return "take_profit", price
            if self._config.stop_loss is not None and pnl_pct <= -self._config.stop_loss:
                return "stop_loss", price
        return None
```

- [ ] **Step 4: Run tests**

Run:

```bash
python -m pytest tests/test_backtest/test_rules.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/rules.py tests/test_backtest/test_rules.py
git commit -m "feat(backtest): add configurable exit rules"
```

---

## Task 5: Portfolio Simulation

**Files:**
- Create: `backtest/portfolio.py`
- Test: `tests/test_backtest/test_portfolio.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_portfolio.py`:

```python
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
    result = PortfolioSimulator(BacktestConfig(initial_capital=10000.0, hold_days=2)).run(signals, prices)
    assert len(result.trades) == 1
    assert result.trades[0].pnl == 100.0
    assert result.final_capital == 10100.0


def test_portfolio_skips_hold_and_default_sell():
    signals = [
        SignalRecord("600519", "2024-01-02", "HOLD"),
        SignalRecord("600519", "2024-01-03", "SELL"),
    ]
    prices = {"600519": [PriceBar("600519", "2024-01-02", 100, 100, 100, 100)]}
    result = PortfolioSimulator(BacktestConfig(initial_capital=10000.0)).run(signals, prices)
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
    result = PortfolioSimulator(BacktestConfig(initial_capital=10000.0, hold_days=2, max_position_size=0.2)).run(signals, prices)
    assert result.trades[0].position_size == 0.2
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_portfolio.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.portfolio'`.

- [ ] **Step 3: Implement simulator**

Create `backtest/portfolio.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field

from backtest.rules import ExitRuleEngine
from backtest.types import BacktestConfig, EquityPoint, PriceBar, SignalRecord, TradeRecord


@dataclass(frozen=True)
class PortfolioResult:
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

    def run(self, signals: list[SignalRecord], prices: dict[str, list[PriceBar]]) -> PortfolioResult:
        cash = self._config.initial_capital
        trades: list[TradeRecord] = []
        skipped = 0
        missing_prices = 0

        sorted_signals = sorted(signals, key=lambda s: (s.trade_date, s.ticker))
        for signal in sorted_signals:
            if signal.action != "BUY":
                skipped += 1
                continue
            ticker_prices = prices.get(signal.ticker, [])
            if not ticker_prices:
                missing_prices += 1
                continue
            future_signals = [s for s in sorted_signals if s.ticker == signal.ticker and s.trade_date > signal.trade_date]
            exit_decision = self._rules.decide_exit(signal, ticker_prices, future_signals)
            if exit_decision is None:
                missing_prices += 1
                continue

            position_size = min(signal.position_size or self._config.default_position_size, self._config.max_position_size)
            position_value = cash * position_size
            if position_value <= 0 or exit_decision.entry_price <= 0:
                skipped += 1
                continue

            entry_cost = position_value * (self._config.fee_rate + self._config.slippage_rate)
            shares = (position_value - entry_cost) / exit_decision.entry_price
            gross_exit_value = shares * exit_decision.exit_price
            exit_cost = gross_exit_value * (self._config.fee_rate + self._config.slippage_rate)
            pnl = gross_exit_value - exit_cost - position_value
            pnl_pct = pnl / position_value if position_value else 0.0
            cash += pnl
            trades.append(
                TradeRecord(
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
            )

        equity_curve = self._build_equity_curve(trades)
        return PortfolioResult(
            initial_capital=self._config.initial_capital,
            final_capital=round(cash, 6),
            trades=trades,
            equity_curve=equity_curve,
            skipped_signals=skipped,
            missing_price_signals=missing_prices,
        )

    def _build_equity_curve(self, trades: list[TradeRecord]) -> list[EquityPoint]:
        points = [EquityPoint(date="START", cash=self._config.initial_capital, position_value=0.0, total_value=self._config.initial_capital, drawdown=0.0)]
        total = self._config.initial_capital
        peak = total
        for trade in sorted(trades, key=lambda t: t.exit_date):
            total += trade.pnl
            peak = max(peak, total)
            drawdown = (peak - total) / peak if peak > 0 else 0.0
            points.append(EquityPoint(date=trade.exit_date, cash=total, position_value=0.0, total_value=total, drawdown=drawdown))
        return points
```

- [ ] **Step 4: Run tests**

Run:

```bash
python -m pytest tests/test_backtest/test_portfolio.py tests/test_backtest/test_rules.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/portfolio.py tests/test_backtest/test_portfolio.py
git commit -m "feat(backtest): simulate portfolio trades and equity"
```

---

## Task 6: Metrics Calculation

**Files:**
- Create: `backtest/metrics.py`
- Test: `tests/test_backtest/test_metrics.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_metrics.py`:

```python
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
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_metrics.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.metrics'`.

- [ ] **Step 3: Implement metrics calculator**

Create `backtest/metrics.py`:

```python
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
        return BacktestMetrics(
            ticker=ticker,
            period=period,
            total_return=round(total_return, 4),
            max_drawdown=round(max_drawdown, 4),
            sharpe_ratio=round(sharpe, 3),
            win_rate=round(win_rate, 4),
            trade_count=len(trades),
            details={
                "initial_capital": initial_capital,
                "final_capital": round(final_capital, 2),
                "annual_return": round(annual_return, 4),
                "total_trades": len(trades),
                "winning_trades": sum(1 for trade in trades if trade.pnl > 0),
                "losing_trades": sum(1 for trade in trades if trade.pnl <= 0),
                "avg_pnl_pct": round(sum(trade.pnl_pct for trade in trades) / len(trades), 4) if trades else 0.0,
                "avg_holding_days": round(avg_holding_days, 2),
            },
        )

    def _sharpe(self, equity_curve: list[EquityPoint], risk_free_rate: float = 0.03) -> float:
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
        return (avg_return - risk_free_rate / 252) / std_return * math.sqrt(252)

    def _avg_holding_days(self, trades: list[TradeRecord]) -> float:
        if not trades:
            return 0.0
        durations = []
        for trade in trades:
            start = date.fromisoformat(trade.entry_date)
            end = date.fromisoformat(trade.exit_date)
            durations.append(max((end - start).days, 0))
        return sum(durations) / len(durations)

    def _annual_return(self, total_return: float, period: str) -> float:
        if " ~ " not in period:
            return total_return
        start_text, end_text = period.split(" ~ ", 1)
        try:
            days = max((date.fromisoformat(end_text) - date.fromisoformat(start_text)).days, 1)
        except ValueError:
            return total_return
        return (1 + total_return) ** (365 / days) - 1
```

- [ ] **Step 4: Run tests**

Run:

```bash
python -m pytest tests/test_backtest/test_metrics.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/metrics.py tests/test_backtest/test_metrics.py
git commit -m "feat(backtest): calculate enhanced performance metrics"
```

---

## Task 7: Report and Export Writer

**Files:**
- Create: `backtest/reporter.py`
- Test: `tests/test_backtest/test_reporter.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_backtest/test_reporter.py`:

```python
from pathlib import Path

from agents.common.states import BacktestMetrics
from backtest.reporter import BacktestReporter
from backtest.types import EquityPoint, TradeRecord


def test_reporter_writes_markdown_json_and_csv(tmp_path: Path):
    metrics = BacktestMetrics("600519", "2024-01-02 ~ 2024-01-05", 0.1, 0.02, 1.2, 0.5, 1, {"final_capital": 110000})
    trades = [TradeRecord("600519", "2024-01-02", "2024-01-05", 100, 110, "BUY", 0.1, 100, 1000, 0.1, "fixed_days")]
    curve = [
        EquityPoint("START", 100000, 0, 100000, 0),
        EquityPoint("2024-01-05", 101000, 0, 101000, 0),
    ]
    paths = BacktestReporter(tmp_path).write_all(metrics, trades, curve, {"ticker": "600519"})
    assert paths["markdown"].exists()
    assert paths["summary_json"].exists()
    assert paths["trades_csv"].exists()
    assert paths["equity_csv"].exists()
    assert "回测摘要" in paths["markdown"].read_text(encoding="utf-8")
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_reporter.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'backtest.reporter'`.

- [ ] **Step 3: Implement reporter**

Create `backtest/reporter.py`:

```python
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from agents.common.states import BacktestMetrics
from backtest.types import EquityPoint, TradeRecord


class BacktestReporter:
    def __init__(self, output_dir: str | Path):
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def write_all(
        self,
        metrics: BacktestMetrics,
        trades: list[TradeRecord],
        equity_curve: list[EquityPoint],
        params: dict,
    ) -> dict[str, Path]:
        markdown = self._output_dir / "backtest_report.md"
        summary_json = self._output_dir / "backtest_summary.json"
        trades_csv = self._output_dir / "trades.csv"
        equity_csv = self._output_dir / "equity_curve.csv"

        markdown.write_text(self._render_markdown(metrics, params), encoding="utf-8")
        summary_json.write_text(
            json.dumps({"params": params, "metrics": asdict(metrics)}, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        pd.DataFrame([asdict(trade) for trade in trades]).to_csv(trades_csv, index=False)
        pd.DataFrame([asdict(point) for point in equity_curve]).to_csv(equity_csv, index=False)
        return {
            "markdown": markdown,
            "summary_json": summary_json,
            "trades_csv": trades_csv,
            "equity_csv": equity_csv,
        }

    def _render_markdown(self, metrics: BacktestMetrics, params: dict) -> str:
        annual_return = metrics.details.get("annual_return", 0.0) if metrics.details else 0.0
        final_capital = metrics.details.get("final_capital", 0.0) if metrics.details else 0.0
        return "\n".join([
            "# 回测报告",
            "",
            "## 回测摘要",
            "",
            f"- 股票/组合：`{metrics.ticker}`",
            f"- 回测区间：`{metrics.period}`",
            f"- 最终资金：`{final_capital:,.2f}`",
            f"- 总收益率：`{metrics.total_return:+.2%}`",
            f"- 年化收益率：`{annual_return:+.2%}`",
            f"- 最大回撤：`{metrics.max_drawdown:.2%}`",
            f"- 夏普比率：`{metrics.sharpe_ratio:.2f}`",
            f"- 胜率：`{metrics.win_rate:.2%}`",
            f"- 交易次数：`{metrics.trade_count}`",
            "",
            "## 参数配置",
            "",
            "```json",
            json.dumps(params, ensure_ascii=False, indent=2, default=str),
            "```",
            "",
            "## 风险说明",
            "",
            "本项目仅供学习和研究使用，回测结果不构成投资建议，也不代表未来收益。",
            "",
        ])
```

- [ ] **Step 4: Run tests**

Run:

```bash
python -m pytest tests/test_backtest/test_reporter.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/reporter.py tests/test_backtest/test_reporter.py
git commit -m "feat(backtest): export reports and result files"
```

---

## Task 8: Engine Orchestration and Backward Compatibility

**Files:**
- Modify: `backtest/engine.py`
- Test: `tests/test_backtest/test_engine.py`

- [ ] **Step 1: Add engine tests before implementation**

Append to `tests/test_backtest/test_engine.py`:

```python
from backtest.types import PriceBar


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


def test_backtest_engine_rejects_empty_csv_path(tmp_path):
    engine = BacktestEngine()
    missing = tmp_path / "missing.csv"
    try:
        engine.run_from_csv(signals_file=missing)
    except FileNotFoundError as exc:
        assert "missing.csv" in str(exc)
    else:
        raise AssertionError("run_from_csv should raise FileNotFoundError")
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_backtest/test_engine.py -v
```

Expected: FAIL because `run_from_records()` still uses the old path for dataclass `PriceBar`, and `run_from_csv()` is undefined.

- [ ] **Step 3: Refactor `BacktestEngine` to delegate to new modules**

Modify `backtest/engine.py` so it keeps imports lightweight and preserves existing methods:

```python
from __future__ import annotations

from pathlib import Path

from agents.common.states import BacktestMetrics
from backtest.metrics import MetricsCalculator
from backtest.portfolio import PortfolioSimulator
from backtest.price_loader import PriceLoader
from backtest.signal_loader import SignalLoader
from backtest.types import BacktestConfig, PriceBar


class BacktestEngine:
    def __init__(self, initial_capital: float = 100_000.0, config: dict | None = None):
        self._initial_capital = initial_capital
        self._config = config or {}

    def run_from_records(
        self,
        records: list[dict],
        price_data: dict[str, list[PriceBar]] | dict[str, dict[str, float]] | None = None,
        hold_days: int = 5,
    ) -> BacktestMetrics:
        if not records:
            return self._empty_metrics("PORTFOLIO")
        signals = SignalLoader().load_from_records(records)
        prices = self._normalize_price_data(price_data)
        if not prices:
            prices = self._fallback_flat_prices(signals)
        return self._run(signals, prices, BacktestConfig(initial_capital=self._initial_capital, hold_days=hold_days))

    def run_from_csv(
        self,
        signals_file: str | Path,
        prices_file: str | Path | None = None,
        config: BacktestConfig | None = None,
    ) -> BacktestMetrics:
        signals_path = Path(signals_file)
        if not signals_path.exists():
            raise FileNotFoundError(str(signals_path))
        signals = SignalLoader().load_from_csv(signals_path)
        if prices_file:
            prices = PriceLoader().load_from_csv(prices_file)
        else:
            tickers = sorted({signal.ticker for signal in signals})
            dates = [signal.trade_date for signal in signals]
            prices = PriceLoader().load_from_fetchers(tickers, min(dates), max(dates))
        return self._run(signals, prices, config or BacktestConfig(initial_capital=self._initial_capital))
```

Also add helper methods in the same class:

```python
    def _run(self, signals, prices, config: BacktestConfig) -> BacktestMetrics:
        portfolio = PortfolioSimulator(config).run(signals, prices)
        dates = [signal.trade_date for signal in signals]
        tickers = sorted({signal.ticker for signal in signals})
        period = f"{min(dates)} ~ {max(dates)}" if dates else "N/A"
        ticker_label = tickers[0] if len(tickers) == 1 else f"PORTFOLIO({len(tickers)})"
        metrics = MetricsCalculator().calculate(
            ticker_label,
            period,
            portfolio.initial_capital,
            portfolio.final_capital,
            portfolio.trades,
            portfolio.equity_curve,
        )
        metrics.details.update({
            "skipped_signals": portfolio.skipped_signals,
            "missing_price_signals": portfolio.missing_price_signals,
            "trades": [trade.__dict__ for trade in portfolio.trades],
            "equity_curve": [point.__dict__ for point in portfolio.equity_curve],
        })
        return metrics

    def _normalize_price_data(self, price_data):
        if not price_data:
            return {}
        first_value = next(iter(price_data.values()), None)
        if isinstance(first_value, list):
            return price_data
        normalized = {}
        for ticker, date_prices in price_data.items():
            normalized[ticker] = [
                PriceBar(ticker=ticker, date=str(date), open=float(close), high=float(close), low=float(close), close=float(close))
                for date, close in sorted(date_prices.items())
            ]
        return normalized

    def _fallback_flat_prices(self, signals):
        prices = {}
        for signal in signals:
            prices.setdefault(signal.ticker, []).append(
                PriceBar(signal.ticker, signal.trade_date, 100.0, 100.0, 100.0, 100.0)
            )
        return prices

    def _empty_metrics(self, ticker: str) -> BacktestMetrics:
        return BacktestMetrics(
            ticker=ticker,
            period="N/A",
            total_return=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            win_rate=0.0,
            trade_count=0,
        )
```

Keep `run_from_db()` and update it to call `run_from_records(records)` after loading DB rows.

- [ ] **Step 4: Run backtest tests**

Run:

```bash
python -m pytest tests/test_backtest/ -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backtest/engine.py tests/test_backtest/test_engine.py
git commit -m "feat(backtest): orchestrate enhanced backtest engine"
```

---

## Task 9: CLI Integration

**Files:**
- Modify: `main.py`
- Test: `tests/test_smoke/test_cli_integration_smoke.py`

- [ ] **Step 1: Add CLI smoke tests**

Append to `tests/test_smoke/test_cli_integration_smoke.py`:

```python
from agents.common.states import BacktestMetrics


def test_cli_backtest_csv_smoke(tmp_path, monkeypatch):
    signals = tmp_path / "signals.csv"
    prices = tmp_path / "prices.csv"
    signals.write_text("ticker,trade_date,action,position_size\n600519,2024-01-02,BUY,0.1\n", encoding="utf-8")
    prices.write_text("ticker,date,close\n600519,2024-01-02,100\n600519,2024-01-03,110\n", encoding="utf-8")

    class FakeBacktestEngine:
        def __init__(self, initial_capital=100000.0, config=None):
            self.initial_capital = initial_capital

        def run_from_csv(self, signals_file, prices_file=None, config=None):
            return BacktestMetrics("600519", "2024-01-02 ~ 2024-01-03", 0.1, 0.0, 1.0, 1.0, 1, {"final_capital": 110000.0})

    monkeypatch.setattr("backtest.engine.BacktestEngine", FakeBacktestEngine)
    result = runner.invoke(main.app, ["backtest", "--signals-file", str(signals), "--prices-file", str(prices)])
    assert result.exit_code == 0
    assert "回测结果" in result.stdout
    assert "600519" in result.stdout


def test_cli_backtest_rejects_ticker_and_tickers_together():
    result = runner.invoke(main.app, ["backtest", "--ticker", "600519", "--tickers", "000858"])
    assert result.exit_code != 0
    assert "请只使用 --ticker 或 --tickers 其中一个" in result.stdout
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_smoke/test_cli_integration_smoke.py::test_cli_backtest_csv_smoke tests/test_smoke/test_cli_integration_smoke.py::test_cli_backtest_rejects_ticker_and_tickers_together -v
```

Expected: FAIL because `main.py` does not yet define `--signals-file`, `--prices-file`, or `--tickers`.

- [ ] **Step 3: Extend CLI parameters and branch logic**

Modify the `backtest()` command in `main.py`:

```python
def backtest(
    ticker: Optional[str] = typer.Option(None, "--ticker", "-t", help="股票代码（不填则回测所有历史记录）"),
    tickers: Optional[str] = typer.Option(None, "--tickers", help="多股票代码，逗号分隔"),
    start: Optional[str] = typer.Option(None, "--start", help="回测开始日期 YYYY-MM-DD"),
    end: Optional[str] = typer.Option(None, "--end", help="回测结束日期 YYYY-MM-DD"),
    capital: float = typer.Option(100000.0, "--capital", "-c", help="初始资金"),
    hold_days: int = typer.Option(5, "--hold-days", help="每笔交易持有天数"),
    exit_rule: str = typer.Option("fixed_days", "--exit-rule", help="平仓规则：fixed_days / signal_flip / mixed"),
    take_profit: Optional[float] = typer.Option(None, "--take-profit", help="止盈比例，如 0.15"),
    stop_loss: Optional[float] = typer.Option(None, "--stop-loss", help="止损比例，如 0.08"),
    fee_rate: float = typer.Option(0.0, "--fee-rate", help="交易费率"),
    slippage_rate: float = typer.Option(0.0, "--slippage-rate", help="滑点比例"),
    signals_file: Optional[str] = typer.Option(None, "--signals-file", help="信号 CSV 文件"),
    prices_file: Optional[str] = typer.Option(None, "--prices-file", help="价格 CSV 文件"),
    output: str = typer.Option("console", "--output", "-o", help="输出方式：console / markdown / json"),
    output_dir: str = typer.Option("./results/backtests", "--output-dir", help="回测输出目录"),
):
```

Inside the command, validate and route:

```python
    if ticker and tickers:
        console.print("[red]错误：请只使用 --ticker 或 --tickers 其中一个[/red]")
        raise typer.Exit(code=1)

    from backtest.engine import BacktestEngine
    from backtest.reporter import BacktestReporter
    from backtest.types import BacktestConfig

    config = BacktestConfig(
        initial_capital=capital,
        hold_days=hold_days,
        exit_rule=exit_rule,
        take_profit=take_profit,
        stop_loss=stop_loss,
        fee_rate=fee_rate,
        slippage_rate=slippage_rate,
    )
    engine = BacktestEngine(initial_capital=capital)
    with console.status("[bold green]回测计算中..."):
        if signals_file:
            metrics = engine.run_from_csv(signals_file=signals_file, prices_file=prices_file, config=config)
        else:
            selected_ticker = ticker or tickers
            metrics = engine.run_from_db(ticker=selected_ticker, start_date=start, end_date=end)

    if output in {"markdown", "json"}:
        trades = metrics.details.get("trades", []) if metrics.details else []
        curve = metrics.details.get("equity_curve", []) if metrics.details else []
        reporter = BacktestReporter(output_dir)
        paths = reporter.write_all(metrics, trades, curve, {"ticker": ticker, "tickers": tickers, "start": start, "end": end, "capital": capital})
        for label, path in paths.items():
            console.print(f"[green]{label}: {path}[/green]")
```

When reporter receives dict trades from `metrics.details`, Task 7 may need a small helper `coerce_trade_records()` and `coerce_equity_points()`. Add that helper in `reporter.py` in this task if tests expose the mismatch.

- [ ] **Step 4: Run CLI smoke and backtest tests**

Run:

```bash
python -m pytest tests/test_smoke/test_cli_integration_smoke.py tests/test_backtest/ -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add main.py backtest/reporter.py tests/test_smoke/test_cli_integration_smoke.py
git commit -m "feat(backtest): expose enhanced backtest cli"
```

---

## Task 10: Documentation, Full Verification, and Final Commit

**Files:**
- Modify: `README.md`
- Optional test updates if previous tasks reveal an assertion that needs stricter coverage.

- [ ] **Step 1: Update README examples**

Modify the `CLI 常用命令` section in `README.md` so the backtest examples include:

```bash
# 回测：基于历史 AI 分析记录
python main.py backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31

# 回测：多股票组合
python main.py backtest --tickers "600519,000858,300750" --start 2024-01-01 --end 2024-12-31

# 回测：CSV 输入 + Markdown 报告
python main.py backtest --signals-file ./examples/signals.csv --prices-file ./examples/prices.csv --output markdown --output-dir ./results/backtests
```

Add one short note near `配置详解`:

```markdown
- 回测：默认读取本地 `analysis_records` 历史信号；也可以通过 `--signals-file` 和 `--prices-file` 导入 CSV。
```

- [ ] **Step 2: Run targeted documentation check**

Run:

```bash
python -m ruff check .
```

Expected: PASS.

- [ ] **Step 3: Run full tests**

Run:

```bash
python -m pytest tests/ -v --tb=short
```

Expected: PASS.

- [ ] **Step 4: Run a manual CLI smoke with CSV**

Create temporary files in PowerShell:

```powershell
New-Item -ItemType Directory -Force .tmp/backtest-smoke
@"
ticker,trade_date,action,position_size
600519,2024-01-02,BUY,0.1
"@ | Set-Content -Encoding UTF8 .tmp/backtest-smoke/signals.csv
@"
ticker,date,close
600519,2024-01-02,100
600519,2024-01-03,110
"@ | Set-Content -Encoding UTF8 .tmp/backtest-smoke/prices.csv
python main.py backtest --signals-file .tmp/backtest-smoke/signals.csv --prices-file .tmp/backtest-smoke/prices.csv --output markdown --output-dir .tmp/backtest-smoke/out
```

Expected: command exits `0`, prints `回测结果`, and creates `.tmp/backtest-smoke/out/backtest_report.md`.

- [ ] **Step 5: Commit docs and final adjustments**

```bash
git add README.md
git commit -m "docs(readme): document enhanced backtest workflow"
```

- [ ] **Step 6: Confirm clean working tree**

Run:

```bash
git status --short --branch
```

Expected: current branch is clean.

---

## Self-Review Checklist

- Spec coverage: The plan covers signal loading, price loading, trading rules, portfolio simulation, metrics, CLI output, Markdown/CSV/JSON export, CSV input, compatibility, and tests.
- Placeholder scan: This plan contains concrete files, commands, test snippets, implementation snippets, and expected results.
- Type consistency: Shared types are introduced in Task 1 and reused by later modules. `BacktestConfig`, `SignalRecord`, `PriceBar`, `TradeRecord`, and `EquityPoint` names stay consistent across tasks.
- Scope fit: This plan implements the first-phase enhanced AI signal backtest plus CSV input. Advanced strategy registry and multi-strategy comparisons are not included in this implementation plan.

## Execution Options

Plan complete and saved to `docs/superpowers/plans/2026-05-05-backtest-enhancement.md`. Two execution options:

**1. Subagent-Driven (recommended)** - Dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints.

Which approach?
