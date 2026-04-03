"""回测引擎 - 基于历史分析记录模拟交易策略绩效"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from loguru import logger
from finmind.agents.common.states import BacktestMetrics


@dataclass
class Trade:
    ticker: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    action: str
    position_size: float
    pnl: float
    pnl_pct: float


class BacktestEngine:
    """基于历史分析信号的回测引擎

    工作原理：
    1. 读取历史分析记录（AnalysisRecord）
    2. 按信号模拟买入/卖出
    3. 计算总收益、最大回撤、夏普比率等指标
    """

    def __init__(self, initial_capital: float = 100_000.0, config: dict | None = None):
        self._initial_capital = initial_capital
        self._config = config or {}

    def run_from_records(
        self,
        records: list[dict],
        price_data: dict[str, dict[str, float]] | None = None,
        hold_days: int = 5,
    ) -> BacktestMetrics:
        """基于历史分析记录回测

        Args:
            records: 分析记录列表，每条包含 ticker, trade_date, decision_json
            price_data: {ticker: {date: close_price}} 的价格数据
            hold_days: 持有天数

        Returns:
            BacktestMetrics 对象
        """
        if not records:
            return BacktestMetrics(
                ticker="PORTFOLIO",
                period="N/A",
                total_return=0.0,
                max_drawdown=0.0,
                sharpe_ratio=0.0,
                win_rate=0.0,
                trade_count=0,
            )

        trades = []
        capital = self._initial_capital
        equity_curve = [capital]

        for record in sorted(records, key=lambda r: r["trade_date"]):
            ticker = record["ticker"]
            trade_date = record["trade_date"]
            decision = record.get("decision_json", {})
            action = decision.get("action", "HOLD")
            confidence = float(decision.get("confidence", 0.5))
            position_size = float(decision.get("position_size", 0.05))

            if action == "HOLD":
                continue

            if price_data and ticker in price_data:
                prices = price_data[ticker]
                entry_price = prices.get(trade_date)
                if entry_price is None:
                    dates = sorted(prices.keys())
                    future_dates = [d for d in dates if d >= trade_date]
                    if not future_dates:
                        continue
                    entry_price = prices[future_dates[0]]
                    entry_actual_date = future_dates[0]
                else:
                    entry_actual_date = trade_date

                exit_actual_date = self._add_trading_days(entry_actual_date, hold_days, sorted(prices.keys()))
                exit_price = prices.get(exit_actual_date, entry_price * 1.02)
            else:
                entry_price = 100.0
                exit_price = 100.0 * (1.02 if action == "BUY" else 0.98)
                entry_actual_date = trade_date
                exit_actual_date = trade_date

            position_value = capital * min(position_size, 0.2)
            shares = position_value / entry_price if entry_price > 0 else 0

            if action == "BUY":
                pnl = shares * (exit_price - entry_price)
            elif action == "SELL":
                pnl = shares * (entry_price - exit_price)
            else:
                pnl = 0.0

            pnl_pct = pnl / position_value if position_value > 0 else 0.0
            capital += pnl
            equity_curve.append(capital)

            trades.append(Trade(
                ticker=ticker,
                entry_date=entry_actual_date,
                exit_date=exit_actual_date,
                entry_price=entry_price,
                exit_price=exit_price,
                action=action,
                position_size=position_size,
                pnl=pnl,
                pnl_pct=pnl_pct,
            ))

        return self._compute_metrics(trades, equity_curve, records)

    def _add_trading_days(self, start_date: str, days: int, all_dates: list[str]) -> str:
        future = [d for d in all_dates if d > start_date]
        if len(future) >= days:
            return future[days - 1]
        return future[-1] if future else start_date

    def _compute_metrics(
        self,
        trades: list[Trade],
        equity_curve: list[float],
        records: list[dict],
    ) -> BacktestMetrics:
        total_return = (equity_curve[-1] - equity_curve[0]) / equity_curve[0] if equity_curve else 0.0
        max_drawdown = self._calc_max_drawdown(equity_curve)
        sharpe = self._calc_sharpe(equity_curve)
        win_rate = sum(1 for t in trades if t.pnl > 0) / len(trades) if trades else 0.0

        dates = [r["trade_date"] for r in records]
        period = f"{min(dates)} ~ {max(dates)}" if dates else "N/A"

        tickers = list(set(r["ticker"] for r in records))
        ticker_str = tickers[0] if len(tickers) == 1 else f"PORTFOLIO({len(tickers)})"

        return BacktestMetrics(
            ticker=ticker_str,
            period=period,
            total_return=round(total_return, 4),
            max_drawdown=round(max_drawdown, 4),
            sharpe_ratio=round(sharpe, 3),
            win_rate=round(win_rate, 4),
            trade_count=len(trades),
            details={
                "initial_capital": self._initial_capital,
                "final_capital": round(equity_curve[-1] if equity_curve else self._initial_capital, 2),
                "total_trades": len(trades),
                "winning_trades": sum(1 for t in trades if t.pnl > 0),
                "losing_trades": sum(1 for t in trades if t.pnl <= 0),
                "avg_pnl_pct": round(sum(t.pnl_pct for t in trades) / len(trades), 4) if trades else 0.0,
            },
        )

    def _calc_max_drawdown(self, equity_curve: list[float]) -> float:
        if not equity_curve:
            return 0.0
        peak = equity_curve[0]
        max_dd = 0.0
        for val in equity_curve:
            if val > peak:
                peak = val
            dd = (peak - val) / peak if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd
        return max_dd

    def _calc_sharpe(self, equity_curve: list[float], risk_free_rate: float = 0.03) -> float:
        if len(equity_curve) < 2:
            return 0.0
        returns = [(equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
                   for i in range(1, len(equity_curve))]
        if not returns:
            return 0.0
        avg_return = sum(returns) / len(returns)
        std_return = math.sqrt(sum((r - avg_return) ** 2 for r in returns) / len(returns))
        if std_return == 0:
            return 0.0
        daily_rf = risk_free_rate / 252
        return (avg_return - daily_rf) / std_return * math.sqrt(252)

    def run_from_db(
        self,
        ticker: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        db_url: str | None = None,
    ) -> BacktestMetrics:
        """从数据库读取历史分析记录回测"""
        import os
        url = db_url or os.getenv("DATABASE_URL", "sqlite:///finmind.db")
        try:
            from finmind.storage.database import get_engine, get_session
            from finmind.storage.models import AnalysisRecord
            engine = get_engine(url)
            with get_session(engine) as session:
                query = session.query(AnalysisRecord)
                if ticker:
                    query = query.filter_by(ticker=ticker)
                if start_date:
                    query = query.filter(AnalysisRecord.trade_date >= start_date)
                if end_date:
                    query = query.filter(AnalysisRecord.trade_date <= end_date)
                db_records = query.order_by(AnalysisRecord.trade_date).all()

            records = [
                {
                    "ticker": r.ticker,
                    "trade_date": r.trade_date.isoformat(),
                    "decision_json": r.decision_json or {},
                }
                for r in db_records
            ]
            return self.run_from_records(records)
        except Exception as e:
            logger.error(f"Backtest from DB failed: {e}")
            return BacktestMetrics(
                ticker=ticker or "UNKNOWN",
                period="N/A",
                total_return=0.0,
                max_drawdown=0.0,
                sharpe_ratio=0.0,
                win_rate=0.0,
                trade_count=0,
            )
