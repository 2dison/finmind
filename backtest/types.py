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
