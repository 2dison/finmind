from dataclasses import dataclass, field
from typing import Literal, TypedDict


@dataclass
class AnalystSignal:
    analyst_name: str
    direction: Literal["bullish", "bearish", "neutral"]
    confidence: float
    reasoning: str
    metrics: dict[str, float | str] = field(default_factory=dict)


class FinalDecision(TypedDict):
    action: Literal["BUY", "HOLD", "SELL"]
    confidence: float
    reasoning: str
    position_size: float


class DebateEntry(TypedDict):
    round: int
    speaker: str
    stance: Literal["bullish", "bearish", "neutral"]
    argument: str


class AgentState(TypedDict, total=False):
    ticker: str
    trade_date: str
    market: str
    market_report: str
    fundamentals_report: str
    news_report: str
    sentiment_report: str
    analyst_signals: list[AnalystSignal]
    debate_history: list[DebateEntry]
    risk_debate_history: list[DebateEntry]
    final_decision: FinalDecision


@dataclass
class AnalysisResult:
    ticker: str
    trade_date: str
    market: str
    mode: str
    analyst_signals: list[AnalystSignal]
    final_decision: FinalDecision
    report_markdown: str
    elapsed_seconds: float = 0.0


@dataclass
class MarketReviewResult:
    date: str
    market: str
    summary: str
    strategy_suggestion: str
    report_markdown: str


@dataclass
class BacktestMetrics:
    ticker: str
    period: str
    total_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    trade_count: int
    details: dict = field(default_factory=dict)
