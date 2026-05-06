"""回测引擎 - 基于历史分析记录模拟交易策略绩效"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
from datetime import date, timedelta
from pathlib import Path

from loguru import logger
from agents.common.states import BacktestMetrics
from backtest.metrics import MetricsCalculator
from backtest.portfolio import PortfolioSimulator
from backtest.price_loader import PriceLoader
from backtest.signal_loader import SignalLoader
from backtest.types import BacktestConfig, EquityPoint, PriceBar, SignalRecord, TradeRecord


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

    def __init__(
        self,
        initial_capital: float = 100_000.0,
        config: dict | BacktestConfig | None = None,
    ):
        self._initial_capital = initial_capital
        self._config = config

    def run_from_records(
        self,
        records: list[dict],
        price_data: dict[str, dict[str, float] | list[PriceBar]] | None = None,
        hold_days: int | None = None,
    ) -> BacktestMetrics:
        """基于历史分析记录回测

        Args:
            records: 分析记录列表，每条包含 ticker, trade_date, decision_json
            price_data: {ticker: {date: close_price}} 或 {ticker: [PriceBar]} 的价格数据
            hold_days: 持有天数

        Returns:
            BacktestMetrics 对象
        """
        config = (
            self._build_config({"hold_days": hold_days})
            if hold_days is not None
            else self._build_config()
        )
        signals = SignalLoader().load_from_records(records)
        prices = (
            self._normalize_price_data(price_data)
            if price_data
            else self._fallback_flat_prices(signals)
        )
        return self._run(signals, prices, config)

    def run_from_csv(
        self,
        signals_file: str | Path,
        prices_file: str | Path | None = None,
        config: dict | BacktestConfig | None = None,
    ) -> BacktestMetrics:
        """从 CSV 信号文件运行回测，可选加载 CSV 价格文件。"""
        signals_path = Path(signals_file)
        if not signals_path.exists():
            raise FileNotFoundError(signals_path)

        run_config = self._build_config(config)
        signals = SignalLoader().load_from_csv(signals_path)
        data_sources: dict = {}
        if prices_file is None:
            if not signals:
                metrics = self._run(signals, {}, run_config)
                metrics.details["data_sources"] = {"prices": {}}
                return metrics
            dates = [date.fromisoformat(signal.trade_date) for signal in signals]
            tickers = sorted({signal.ticker for signal in signals})
            start_date = min(dates).isoformat()
            end_date = self._fetch_window_end_date(max(dates), run_config.hold_days)
            loader = PriceLoader()
            prices = loader.load_from_fetchers(tickers, start_date, end_date)
            data_sources = {"prices": getattr(loader, "last_audit", {})}
        else:
            prices_path = Path(prices_file)
            if not prices_path.exists():
                raise FileNotFoundError(prices_path)
            prices = PriceLoader().load_from_csv(prices_path)
            data_sources = {"prices": {"source": "csv", "path": str(prices_path)}}
        metrics = self._run(signals, prices, run_config)
        metrics.details["data_sources"] = data_sources
        return metrics

    def _run(
        self,
        signals: list[SignalRecord],
        prices: dict[str, list[PriceBar]],
        config: BacktestConfig,
    ) -> BacktestMetrics:
        if not signals:
            return self._empty_metrics("PORTFOLIO", config.initial_capital)

        result = PortfolioSimulator(config).run(signals, prices)
        period = self._realized_period_label(signals, result.trades, result.equity_curve)
        metrics = MetricsCalculator().calculate(
            ticker=self._ticker_label(signals),
            period=period,
            initial_capital=result.initial_capital,
            final_capital=result.final_capital,
            trades=result.trades,
            equity_curve=result.equity_curve,
        )
        metrics.details.update(
            {
                "trades": [asdict(trade) for trade in result.trades],
                "equity_curve": [asdict(point) for point in result.equity_curve],
                "skipped_signals": result.skipped_signals,
                "missing_price_signals": result.missing_price_signals,
            }
        )
        return metrics

    def _build_config(
        self, override: dict | BacktestConfig | None = None
    ) -> BacktestConfig:
        config = BacktestConfig(initial_capital=self._initial_capital)
        config = self._merge_config(config, self._config)
        return self._merge_config(config, override)

    def _merge_config(
        self, config: BacktestConfig, override: dict | BacktestConfig | None
    ) -> BacktestConfig:
        if override is None:
            return config
        if isinstance(override, BacktestConfig):
            values = asdict(override)
            values.pop("initial_capital", None)
        else:
            values = dict(override)
        allowed = {field.name for field in fields(BacktestConfig)}
        return replace(
            config, **{key: value for key, value in values.items() if key in allowed}
        )

    def _fetch_window_end_date(self, max_signal_date: date, hold_days: int) -> str:
        buffer_days = max(hold_days * 3, hold_days + 7, 14)
        return (max_signal_date + timedelta(days=buffer_days)).isoformat()

    def _normalize_price_data(
        self, price_data: dict[str, dict[str, float] | list[PriceBar]]
    ) -> dict[str, list[PriceBar]]:
        normalized: dict[str, list[PriceBar]] = {}
        for ticker, values in price_data.items():
            if isinstance(values, list):
                normalized[str(ticker)] = sorted(values, key=lambda bar: bar.date)
                continue

            bars = [
                PriceBar(
                    str(ticker),
                    str(date),
                    float(close),
                    float(close),
                    float(close),
                    float(close),
                )
                for date, close in values.items()
            ]
            normalized[str(ticker)] = sorted(bars, key=lambda bar: bar.date)
        return normalized

    def _fallback_flat_prices(
        self, signals: list[SignalRecord]
    ) -> dict[str, list[PriceBar]]:
        prices: dict[str, list[PriceBar]] = {}
        for signal in signals:
            prices.setdefault(signal.ticker, []).append(
                PriceBar(signal.ticker, signal.trade_date, 100.0, 100.0, 100.0, 100.0)
            )
        return {
            ticker: sorted(bars, key=lambda bar: bar.date)
            for ticker, bars in prices.items()
        }

    def _empty_metrics(
        self, ticker: str, initial_capital: float | None = None
    ) -> BacktestMetrics:
        capital = self._initial_capital if initial_capital is None else initial_capital
        return BacktestMetrics(
            ticker=ticker,
            period="N/A",
            total_return=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            win_rate=0.0,
            trade_count=0,
            details={
                "initial_capital": capital,
                "final_capital": capital,
                "trades": [],
                "equity_curve": [],
                "skipped_signals": 0,
                "missing_price_signals": 0,
            },
        )

    def _period_label(self, signals: list[SignalRecord]) -> str:
        dates = [signal.trade_date for signal in signals]
        return f"{min(dates)} ~ {max(dates)}" if dates else "N/A"

    def _realized_period_label(
        self,
        signals: list[SignalRecord],
        trades: list[TradeRecord],
        equity_curve: list[EquityPoint],
    ) -> str:
        """回测展示区间：优先用成交价与权益曲线（排除 START），无成交时回退信号日期。"""
        collected: list[date] = []
        for point in equity_curve:
            if point.date == "START":
                continue
            try:
                collected.append(date.fromisoformat(point.date))
            except ValueError:
                continue
        for trade in trades:
            for dstr in (trade.entry_date, trade.exit_date):
                try:
                    collected.append(date.fromisoformat(dstr))
                except ValueError:
                    continue
        if collected:
            lo, hi = min(collected), max(collected)
            return f"{lo.isoformat()} ~ {hi.isoformat()}"
        return self._period_label(signals)

    def _ticker_label(self, signals: list[SignalRecord]) -> str:
        tickers = sorted({signal.ticker for signal in signals})
        return tickers[0] if len(tickers) == 1 else f"PORTFOLIO({len(tickers)})"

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
            from storage.database import get_engine, get_session
            from storage.models import AnalysisRecord
            engine = get_engine(url)
            with get_session(engine) as session:
                query = session.query(AnalysisRecord)
                if ticker is not None:
                    stripped = ticker.strip()
                    if stripped:
                        tickers_list = [
                            t.strip() for t in stripped.split(",") if t.strip()
                        ]
                        if tickers_list:
                            if len(tickers_list) == 1:
                                query = query.filter_by(ticker=tickers_list[0])
                            else:
                                query = query.filter(
                                    AnalysisRecord.ticker.in_(tickers_list)
                                )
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
        except Exception as exc:
            logger.exception("Backtest from DB failed")
            raise RuntimeError(f"回测读取数据库失败：{exc}") from exc
